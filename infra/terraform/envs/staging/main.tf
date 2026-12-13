terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.80" }
  }
  backend "s3" {
    bucket         = "sanad-terraform-state"
    key            = "envs/staging/terraform.tfstate"
    region         = "me-central-1"
    dynamodb_table = "sanad-terraform-locks"
    encrypt        = true
  }
}

provider "aws" {
  region = "me-central-1"
  default_tags {
    tags = { project = "sanad", environment = "staging", owner = "platform-team", managed_by = "terraform" }
  }
}

module "platform" {
  source = "../../modules/platform"

  name        = "sanad-staging"
  environment = "staging"
  vpc_cidr    = "10.41.0.0/16"
  azs         = ["me-central-1a", "me-central-1b"]
  node_min    = 2
  node_max    = 4
}

output "cluster_name" { value = module.platform.cluster_name }
output "app_secret_arn" { value = module.platform.app_secret_arn }
