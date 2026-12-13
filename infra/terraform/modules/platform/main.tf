# Network → Kubernetes → managed data stores, all private. Only the load balancer is public.

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.16"

  name            = var.name
  cidr            = var.vpc_cidr
  azs             = var.azs
  private_subnets = [for i, _ in var.azs : cidrsubnet(var.vpc_cidr, 4, i)]
  public_subnets  = [for i, _ in var.azs : cidrsubnet(var.vpc_cidr, 8, 200 + i)]

  enable_nat_gateway     = true
  single_nat_gateway     = var.environment != "prod" # prod: one NAT per AZ (no single point of failure)
  enable_dns_hostnames   = true
  public_subnet_tags     = { "kubernetes.io/role/elb" = 1 }
  private_subnet_tags    = { "kubernetes.io/role/internal-elb" = 1 }
  tags                   = var.tags
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.31"

  cluster_name                   = var.name
  cluster_version                = var.kubernetes_version
  vpc_id                         = module.vpc.vpc_id
  subnet_ids                     = module.vpc.private_subnets
  cluster_endpoint_public_access = false # API server reachable only from the VPC / VPN
  enable_irsa                    = true  # pods get AWS permissions via IAM roles, not keys

  eks_managed_node_groups = {
    default = {
      instance_types = var.node_instance_types
      min_size       = var.node_min
      max_size       = var.node_max
      desired_size   = var.node_min
    }
  }
  tags = var.tags
}

# ---------------------------------------------------------------- PostgreSQL
resource "random_password" "db" {
  length  = 32
  special = false
}

module "db" {
  source  = "terraform-aws-modules/rds/aws"
  version = "~> 6.10"

  identifier           = "${var.name}-pg"
  engine               = "postgres"
  engine_version       = "16"
  family               = "postgres16"
  major_engine_version = "16"
  instance_class       = var.db_instance_class
  allocated_storage    = 50
  max_allocated_storage = 500
  storage_encrypted    = true

  db_name  = "sanad"
  username = "sanad"
  password = random_password.db.result
  manage_master_user_password = false
  port     = 5432

  multi_az                = var.db_multi_az
  db_subnet_group_name    = module.vpc.database_subnet_group_name
  subnet_ids              = module.vpc.private_subnets
  create_db_subnet_group  = true
  vpc_security_group_ids  = [aws_security_group.data.id]
  backup_retention_period = var.environment == "prod" ? 30 : 7
  deletion_protection     = var.environment == "prod"
  performance_insights_enabled = true
  tags                    = var.tags
}

# ---------------------------------------------------------------- Redis
resource "aws_elasticache_subnet_group" "redis" {
  name       = "${var.name}-redis"
  subnet_ids = module.vpc.private_subnets
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "${var.name}-redis"
  description                = "Sanad cache, rate limits, live fan-out"
  engine                     = "redis"
  engine_version             = "7.1"
  node_type                  = var.redis_node_type
  num_cache_clusters         = var.environment == "prod" ? 2 : 1
  automatic_failover_enabled = var.environment == "prod"
  subnet_group_name          = aws_elasticache_subnet_group.redis.name
  security_group_ids         = [aws_security_group.data.id]
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  tags                       = var.tags
}

# ---------------------------------------------------------------- RabbitMQ
resource "random_password" "mq" {
  length  = 32
  special = false
}

resource "aws_mq_broker" "rabbit" {
  broker_name         = "${var.name}-mq"
  engine_type         = "RabbitMQ"
  engine_version      = "3.13"
  host_instance_type  = var.mq_instance_type
  deployment_mode     = var.environment == "prod" ? "CLUSTER_MULTI_AZ" : "SINGLE_INSTANCE"
  publicly_accessible = false
  subnet_ids          = var.environment == "prod" ? module.vpc.private_subnets : [module.vpc.private_subnets[0]]
  security_groups     = [aws_security_group.data.id]
  auto_minor_version_upgrade = true

  user {
    username = "sanad"
    password = random_password.mq.result
  }
  tags = var.tags
}

# ---------------------------------------------------------------- network access to data stores
resource "aws_security_group" "data" {
  name        = "${var.name}-data"
  description = "Postgres, Redis and RabbitMQ: reachable only from EKS nodes"
  vpc_id      = module.vpc.vpc_id
  tags        = var.tags
}

resource "aws_vpc_security_group_ingress_rule" "from_eks" {
  for_each                     = { postgres = 5432, redis = 6379, amqps = 5671 }
  security_group_id            = aws_security_group.data.id
  referenced_security_group_id = module.eks.node_security_group_id
  from_port                    = each.value
  to_port                      = each.value
  ip_protocol                  = "tcp"
  description                  = "EKS nodes to ${each.key}"
}

# ---------------------------------------------------------------- secrets for the app
# External Secrets Operator in the cluster syncs this into the `sanad-secrets` Kubernetes Secret.
resource "aws_secretsmanager_secret" "app" {
  name = "${var.name}/sanad-secrets"
  tags = var.tags
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id = aws_secretsmanager_secret.app.id
  secret_string = jsonencode({
    SANAD_DATABASE_URL = "postgresql+asyncpg://sanad:${random_password.db.result}@${module.db.db_instance_address}:5432/sanad"
    SANAD_REDIS_URL    = "rediss://${aws_elasticache_replication_group.redis.primary_endpoint_address}:6379/0"
    SANAD_RABBITMQ_URL = "amqps://sanad:${random_password.mq.result}@${replace(aws_mq_broker.rabbit.instances[0].endpoints[0], "amqps://", "")}"
  })
}
