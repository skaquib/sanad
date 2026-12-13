# Terraform: SaaS infrastructure (AWS, me-central-1 / UAE region)

Infrastructure as Code for the managed SaaS environments. On-prem customers don't use this:
they bring their own infrastructure and install with the air-gap bundle.

```
infra/terraform/
├── modules/platform/      reusable: VPC, EKS, RDS Postgres, ElastiCache Redis, Amazon MQ, secrets
└── envs/
    ├── staging/           small instances, single NAT
    └── prod/              multi-AZ, deletion protection, bigger instances
```

## Workflow (same as application code: PR → review → apply)

```bash
cd infra/terraform/envs/staging
terraform init            # remote state in S3, locking in DynamoDB (backend.tf)
terraform fmt -check && terraform validate
terraform plan -out plan.tfplan     # CI posts this plan as a PR comment for review
terraform apply plan.tfplan          # only after the PR is approved and merged
```

Rules:

- Never `apply` from a laptop to prod. CI applies after merge, using an OIDC-federated role
  (no long-lived AWS keys).
- State is remote and locked; never edit it by hand (`terraform state mv` for refactors).
- Everything tagged with `project`, `environment` and `owner` for cost reporting.
- Pulumi would work equally well (TypeScript/Python instead of HCL); Terraform was chosen
  because the platform team and most UAE government cloud teams already use it.
