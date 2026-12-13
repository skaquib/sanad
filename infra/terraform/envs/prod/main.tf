terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.80" }
  }
  # Remote state: shared by the team and CI, with locking so two applies can't collide.
  backend "s3" {
    bucket         = "sanad-terraform-state"
    key            = "envs/prod/terraform.tfstate"
    region         = "me-central-1"
    dynamodb_table = "sanad-terraform-locks"
    encrypt        = true
  }
}

provider "aws" {
  region = "me-central-1" # UAE region: data residency requirement for government customers
  default_tags {
    tags = { project = "sanad", environment = "prod", owner = "platform-team", managed_by = "terraform" }
  }
}

module "platform" {
  source = "../../modules/platform"

  name                = "sanad-prod"
  environment         = "prod"
  vpc_cidr            = "10.40.0.0/16"
  azs                 = ["me-central-1a", "me-central-1b", "me-central-1c"]
  node_instance_types = ["m6i.xlarge"]
  node_min            = 3
  node_max            = 12
  db_instance_class   = "db.r6g.large"
  db_multi_az         = true
  redis_node_type     = "cache.r6g.large"
}

output "cluster_name" { value = module.platform.cluster_name }
output "app_secret_arn" { value = module.platform.app_secret_arn }
