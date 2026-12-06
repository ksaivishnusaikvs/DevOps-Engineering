============================Method 1 ===========================
#!/usr/bin/env python3
"""
AWS Tag Manager - Production Edition v3.0
==========================================
Enterprise-grade AWS resource tagging tool.

NEW in v3.0:
  - Fully dynamic dependency graph: every service declares upstream/downstream
    dependencies; chains resolve transitively and automatically.
  - Resources shared across multiple services are discovered and annotated
    with their full dependency tree.
  - Mode 11 — Shared Resources Explorer: surfaces resources consumed by
    2+ services, with dependency heat-maps and cross-service impact analysis.
  - LinkedServiceMap is now data-driven: adding a new service automatically
    propagates correct tagging behaviour to all dependent services.

Modes:
  1)  Automatic Tagging          - All services, all regions
  2)  Create SCP + Tag Policy    - Governance policy management
  3)  Manual Interactive Tagging - Service → resource → tag
  4)  Automatic Tagging          - Region-wise selection
  5)  List Tagged Resources       - Filter & export tagged resources
  6)  Untag Resources             - Remove tags (with mandatory backup)
  7)  Show All Services           - Full service catalogue reminder
  8)  Tagging Status Overview     - Tagged/untagged analytics dashboard
  9)  Linked Service Tagging      - Tag anchor service + all dependents
  10) Restore Removed Tags        - Replay backups to re-tag resources
  11) Shared Resources Explorer   - Discover resources shared across services

Production Features:
  - Dynamic dependency graph with transitive resolution
  - Shared-resource detection with consumer cardinality
  - Structured JSON logging (CloudWatch-compatible)
  - Mandatory backup before any untag operation
  - Idempotent tagging (skip already-compliant resources)
  - Batch API calls (20 ARNs/request; SDK best practice)
  - Graceful pagination across all list APIs
  - Input validation (length, charset, empty-guard)
  - Retry with exponential back-off on throttle / transient errors
  - Dry-run flag for every destructive operation
  - Export to JSON / CSV
  - Per-region error isolation (one failing region never aborts others)
"""

from __future__ import annotations

import boto3
import botocore
import botocore.exceptions
import csv
import json
import logging
import math
import os
import sys
import time
import traceback
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.theme import Theme
from rich.tree import Tree

# ── Logging ─────────────────────────────────────────────────────────────────

LOG_DIR = Path(os.environ.get("TAG_MANAGER_LOG_DIR", "./logs"))
LOG_DIR.mkdir(parents=True, exist_ok=True)
_log_file = LOG_DIR / f"tag_manager_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":%(message)s}',
    handlers=[
        logging.FileHandler(_log_file),
        logging.StreamHandler(sys.stderr),
    ],
)
logger = logging.getLogger("aws_tag_manager")

# ── Console ──────────────────────────────────────────────────────────────────

_theme = Theme({
    "info":    "cyan",
    "success": "bold green",
    "warn":    "bold yellow",
    "error":   "bold red",
    "title":   "bold magenta",
    "dim":     "dim white",
    "shared":  "bold blue",
    "dep":     "bold yellow",
    "heat_hi": "bold red",
    "heat_md": "bold yellow",
    "heat_lo": "bold green",
})
console = Console(theme=_theme)

# ── Constants ────────────────────────────────────────────────────────────────

BACKUP_DIR = Path(os.environ.get("TAG_MANAGER_BACKUP_DIR", "./tag_backups"))
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

MAX_TAG_KEY_LEN   = 128
MAX_TAG_VALUE_LEN = 256
BATCH_SIZE        = 20
MAX_RETRIES       = 5
BASE_BACKOFF_SEC  = 1.0

# Full service catalogue
AWS_SERVICES: list[str] = [
    "ec2","lightsail","lambda","batch","elasticbeanstalk","serverlessrepo",
    "outposts","imagebuilder","apprunner","simspaceweaver","parallelcluster","globalview",
    "ecs","eks","openshift","ecr","s3","efs","fsx","glacier","storagegateway","backup",
    "recyclebin","drs","rds","aurora","elasticache","neptune","docdb","keyspaces",
    "timestream","dynamodb","aurora-dsql","memorydb","oracle","mysql","postgres",
    "migrationhub","mgn","discovery","dms","transfer","snow","datasync","transform",
    "mainframe","elasticvmware","vpc","cloudfront","apigateway","directconnect",
    "appmesh","globalaccelerator","route53","datatransfer","cloudmap","arc","tnb",
    "codecommit","codebuild","codedeploy","codepipeline","cloud9","cloudshell",
    "xray","fis","composer","appstudio","appconfig","codeartifact","codecatalyst",
    "qdeveloper","iq","managedservices","activate","repost","support",
    "managedblockchain","groundstation","braket","organizations","cloudwatch",
    "autoscaling","cloudformation","config","servicecatalog","ssm","trustedadvisor",
    "controltower","wellarchitected","chatbot","launchwizard","computeoptimizer",
    "resourcegroups","grafana","prometheus","resiliencehub","incidentmanager",
    "health","proton","notifications","cloudtrail","licensemanager","resourceexplorer",
    "servicequotas","kinesisvideo","mediaconvert","medialive","mediapackage",
    "mediastore","mediatailor","elastictranscoder","ivs","deadline","mediaconnect",
    "sagemaker","a2i","codeguru","devopsguru","comprehend","forecast","frauddetector",
    "kendra","personalize","polly","rekognition","textract","transcribe","translate",
    "deepracer","panorama","monitron","healthlake","lookoutvision","lookoutequipment",
    "lookoutmetrics","qbusiness","healthomics","bedrock","bedrock-agentcore","q",
    "comprehendmedical","lex","healthimaging","athena","redshift","cloudsearch",
    "opensearch","kinesis","quicksight","dataexchange","lakeformation","msk",
    "databrew","finspace","flink","emr","cleanrooms","entityresolution","glue",
    "firehose","datazone","ram","cognito","secretsmanager","guardduty","inspector",
    "macie","sso","acm","kms","cloudhsm","ds","fms","artifact","detective","signer",
    "securitylake","verifiedpermissions","auditmanager","securityhub","iam","waf",
    "shield","pcaconnector","cryptography","sir","marketplace","billingconductor",
    "ce","budgets","amplify","appsync","devicefarm","location","stepfunctions",
    "appflow","mq","sns","sqs","swf","airflow","b2b","eventbridge","connect","chime",
    "ses","workdocs","workmail","supplychain","pinpoint","oneenterprise","wickr",
    "appfabric","eum","chimesdk","workspaces","appstream","thinclient","securebrowser",
    "iotanalytics","iotdefender","iotdevice","greengrass","iotsitewise","iotcore",
    "iot-twinmaker","iotevents","fleetwise","gamelift-servers","gamelift-streams",
]

# ══════════════════════════════════════════════════════════════════════════════
#  DYNAMIC SERVICE DEPENDENCY GRAPH
#
#  Each entry declares:
#    label       — human-readable name
#    description — what gets tagged
#    resource_types — ARN resource-type fragments owned by this service
#    depends_on  — services this service directly depends on (upstream)
#    depended_by — services that depend on THIS service (downstream consumers)
#    shared_resource_types — resource types that may appear in multiple services
#    discover_fn — name of discovery function (resolved at runtime)
#
#  The graph engine resolves transitive chains automatically.
# ══════════════════════════════════════════════════════════════════════════════

SERVICE_GRAPH: dict[str, dict] = {
    # ── Compute ──────────────────────────────────────────────────────────────
    "ec2": {
        "label": "EC2 Instances",
        "description": "EC2 instances, EBS volumes, ENIs, EIPs, security groups, AMIs, key pairs, placement groups",
        "resource_types": ["instance","volume","network-interface","elastic-ip",
                           "security-group","snapshot","image","launch-template",
                           "key-pair","placement-group"],
        "depends_on": ["vpc","iam","kms","s3","cloudwatch","autoscaling"],
        "depended_by": ["ecs","eks","emr","sagemaker","batch","elasticbeanstalk",
                        "elb","autoscaling"],
        "shared_resource_types": ["security-group","volume","network-interface",
                                   "elastic-ip","image"],
        "discover_fn": "_discover_ec2_linked",
    },
    "ecs": {
        "label": "ECS Clusters + Services + Tasks",
        "description": "ECS clusters, services, task definitions; underlying EC2 or Fargate",
        "resource_types": ["cluster","service","task-definition","container-instance"],
        "depends_on": ["ec2","vpc","iam","ecr","elb","cloudwatch","s3"],
        "depended_by": ["codepipeline","codedeploy","apprunner"],
        "shared_resource_types": ["security-group","network-interface"],
        "discover_fn": "_discover_ecs_linked",
    },
    "eks": {
        "label": "EKS Clusters + Node Groups",
        "description": "EKS managed clusters, node groups, Fargate profiles",
        "resource_types": ["cluster","nodegroup","fargate-profile","addon"],
        "depends_on": ["ec2","vpc","iam","ecr","elb","cloudwatch","kms"],
        "depended_by": ["codepipeline"],
        "shared_resource_types": ["security-group","network-interface","volume"],
        "discover_fn": "_discover_eks_linked",
    },
    "lambda": {
        "label": "Lambda Functions + Layers + Event Sources",
        "description": "Lambda functions, versions, aliases, layers, event source mappings",
        "resource_types": ["function","layer","event-source-mapping"],
        "depends_on": ["iam","vpc","kms","s3","dynamodb","sqs","sns","kinesis",
                       "cloudwatch","apigateway","eventbridge"],
        "depended_by": ["apigateway","eventbridge","stepfunctions","codepipeline"],
        "shared_resource_types": ["security-group","network-interface"],
        "discover_fn": "_discover_lambda_linked",
    },
    "batch": {
        "label": "AWS Batch — Compute Environments + Job Queues",
        "description": "Batch compute environments, job queues, job definitions",
        "resource_types": ["compute-environment","job-queue","job-definition"],
        "depends_on": ["ec2","iam","vpc","s3","ecs"],
        "depended_by": [],
        "shared_resource_types": ["security-group"],
        "discover_fn": None,
    },
    "autoscaling": {
        "label": "Auto Scaling Groups + Policies",
        "description": "ASGs, scaling policies, launch configurations, launch templates",
        "resource_types": ["auto-scaling-group","launch-configuration","scaling-policy"],
        "depends_on": ["ec2","elb","cloudwatch"],
        "depended_by": ["ec2","ecs","eks"],
        "shared_resource_types": ["launch-template"],
        "discover_fn": "_discover_autoscaling_linked",
    },

    # ── Containers / Serverless ───────────────────────────────────────────────
    "ecr": {
        "label": "ECR Repositories",
        "description": "Container image repositories and lifecycle policies",
        "resource_types": ["repository"],
        "depends_on": ["kms","iam"],
        "depended_by": ["ecs","eks","codebuild","apprunner"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "apprunner": {
        "label": "App Runner Services + Connectors",
        "description": "Managed container services and VPC connectors",
        "resource_types": ["service","vpc-connector","observability-configuration"],
        "depends_on": ["ecr","iam","vpc","kms","cloudwatch"],
        "depended_by": [],
        "shared_resource_types": ["security-group"],
        "discover_fn": None,
    },

    # ── Networking ────────────────────────────────────────────────────────────
    "vpc": {
        "label": "VPC + Subnets + Route Tables + Gateways",
        "description": "VPCs, subnets, route tables, internet/NAT gateways, VPC endpoints, peering",
        "resource_types": ["vpc","subnet","route-table","internet-gateway",
                           "nat-gateway","vpc-endpoint","vpc-peering-connection",
                           "network-acl","dhcp-options"],
        "depends_on": [],
        "depended_by": ["ec2","ecs","eks","rds","elasticache","lambda","elb",
                        "directconnect","vpn"],
        "shared_resource_types": ["subnet","security-group","route-table"],
        "discover_fn": "_discover_vpc_linked",
    },
    "elb": {
        "label": "Load Balancers (ALB/NLB/CLB) + Target Groups",
        "description": "All load balancers and their target groups",
        "resource_types": ["loadbalancer","targetgroup","listener","rule"],
        "depends_on": ["ec2","vpc","iam","acm","waf"],
        "depended_by": ["ecs","eks","autoscaling","apigateway"],
        "shared_resource_types": ["security-group"],
        "discover_fn": "_discover_elb_linked",
    },
    "apigateway": {
        "label": "API Gateway REST + HTTP + WebSocket",
        "description": "APIs, stages, deployments, authorisers, domain names",
        "resource_types": ["restapi","stage","deployment","authorizer","domain-name"],
        "depends_on": ["lambda","iam","cognito","waf","cloudwatch","acm","vpc"],
        "depended_by": ["amplify"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "cloudfront": {
        "label": "CloudFront Distributions + Functions + OAC",
        "description": "CDN distributions, functions, origin access controls",
        "resource_types": ["distribution","function","origin-access-control"],
        "depends_on": ["s3","elb","acm","waf","lambda"],
        "depended_by": ["amplify"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "route53": {
        "label": "Route 53 Hosted Zones + Records + Health Checks",
        "description": "DNS hosted zones, records, health checks, resolver rules",
        "resource_types": ["hostedzone","healthcheck","resolver-rule"],
        "depends_on": ["elb","cloudfront","apigateway"],
        "depended_by": [],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "directconnect": {
        "label": "Direct Connect — Connections + Virtual Interfaces",
        "description": "DX connections, virtual interfaces, gateways, LAGs",
        "resource_types": ["connection","virtual-interface","gateway","lag"],
        "depends_on": ["vpc"],
        "depended_by": [],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Storage ───────────────────────────────────────────────────────────────
    "s3": {
        "label": "S3 Buckets (global)",
        "description": "Object storage buckets across all regions",
        "resource_types": ["bucket"],
        "depends_on": ["kms","iam"],
        "depended_by": ["ec2","ecs","eks","lambda","glue","emr","sagemaker",
                        "cloudfront","cloudtrail","config","backup","athena",
                        "redshift","codepipeline","codebuild"],
        "shared_resource_types": ["bucket"],
        "discover_fn": None,
    },
    "efs": {
        "label": "EFS File Systems + Access Points + Mount Targets",
        "description": "Elastic file systems and mount targets",
        "resource_types": ["file-system","access-point","mount-target"],
        "depends_on": ["vpc","kms","iam"],
        "depended_by": ["ec2","ecs","eks","lambda"],
        "shared_resource_types": ["file-system"],
        "discover_fn": None,
    },
    "fsx": {
        "label": "FSx File Systems",
        "description": "FSx for Windows / Lustre / ONTAP / OpenZFS",
        "resource_types": ["file-system","backup","volume"],
        "depends_on": ["vpc","kms","s3"],
        "depended_by": ["ec2","sagemaker"],
        "shared_resource_types": ["file-system"],
        "discover_fn": None,
    },
    "backup": {
        "label": "AWS Backup — Vaults + Plans + Jobs",
        "description": "Centralised backup vaults, plans, selections, recovery points",
        "resource_types": ["backup-vault","backup-plan","recovery-point"],
        "depends_on": ["s3","efs","rds","dynamodb","ec2","kms"],
        "depended_by": [],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Databases ─────────────────────────────────────────────────────────────
    "rds": {
        "label": "RDS Instances + Aurora + Snapshots + Parameter Groups",
        "description": "DB instances, clusters, snapshots, parameter groups, option groups, subnet groups",
        "resource_types": ["db","db-snapshot","db-parameter-group",
                           "db-option-group","db-subnet-group","db-cluster"],
        "depends_on": ["vpc","kms","iam","s3","cloudwatch"],
        "depended_by": ["lambda","ecs","eks","sagemaker","glue","dms"],
        "shared_resource_types": ["db-subnet-group","db-parameter-group"],
        "discover_fn": "_discover_rds_linked",
    },
    "aurora": {
        "label": "Aurora Clusters + Global Databases",
        "description": "Aurora clusters (MySQL/PostgreSQL compatible), global databases",
        "resource_types": ["cluster","cluster-snapshot","global-cluster"],
        "depends_on": ["vpc","kms","iam","rds"],
        "depended_by": ["lambda","ecs","glue"],
        "shared_resource_types": ["db-subnet-group"],
        "discover_fn": None,
    },
    "dynamodb": {
        "label": "DynamoDB Tables + Global Tables + Streams + Backups",
        "description": "DynamoDB tables, global tables, backups, Kinesis stream integrations",
        "resource_types": ["table","backup","global-table"],
        "depends_on": ["iam","kms","kinesis"],
        "depended_by": ["lambda","ecs","appsync","glue"],
        "shared_resource_types": ["table"],
        "discover_fn": None,
    },
    "elasticache": {
        "label": "ElastiCache Clusters + Replication Groups",
        "description": "Redis/Memcached clusters, replication groups, snapshots",
        "resource_types": ["cluster","replication-group","snapshot","subnet-group",
                           "parameter-group"],
        "depends_on": ["vpc","kms"],
        "depended_by": ["ec2","ecs","lambda"],
        "shared_resource_types": ["subnet-group"],
        "discover_fn": None,
    },
    "redshift": {
        "label": "Redshift Clusters + Serverless + Snapshots",
        "description": "Redshift clusters, namespaces, workgroups, parameter groups",
        "resource_types": ["cluster","snapshot","cluster-parameter-group",
                           "cluster-subnet-group","namespace","workgroup"],
        "depends_on": ["vpc","kms","iam","s3"],
        "depended_by": ["glue","quicksight","sagemaker"],
        "shared_resource_types": ["cluster-subnet-group"],
        "discover_fn": None,
    },
    "opensearch": {
        "label": "OpenSearch Service Domains",
        "description": "OpenSearch/Elasticsearch domains, data sources",
        "resource_types": ["domain","data-source"],
        "depends_on": ["vpc","kms","iam"],
        "depended_by": ["lambda","kinesis"],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Messaging / Streaming ─────────────────────────────────────────────────
    "sqs": {
        "label": "SQS Queues (Standard + FIFO)",
        "description": "Standard and FIFO queues",
        "resource_types": ["queue"],
        "depends_on": ["kms","iam"],
        "depended_by": ["lambda","ecs","ec2","sns","eventbridge","stepfunctions"],
        "shared_resource_types": ["queue"],
        "discover_fn": None,
    },
    "sns": {
        "label": "SNS Topics + Subscriptions",
        "description": "Topics and their subscriptions",
        "resource_types": ["topic","subscription"],
        "depends_on": ["kms","iam","sqs","lambda"],
        "depended_by": ["lambda","ecs","cloudwatch","eventbridge"],
        "shared_resource_types": ["topic"],
        "discover_fn": None,
    },
    "kinesis": {
        "label": "Kinesis Data Streams + Firehose + Analytics",
        "description": "Data streams, Firehose delivery streams, Analytics applications",
        "resource_types": ["stream","deliverystream","kinesisanalytics"],
        "depends_on": ["iam","kms","s3","lambda","opensearch","redshift"],
        "depended_by": ["lambda","ecs","glue","sagemaker","dynamodb"],
        "shared_resource_types": ["stream"],
        "discover_fn": None,
    },
    "eventbridge": {
        "label": "EventBridge Buses + Rules + Pipes + Schedules",
        "description": "Event buses, rules, pipes, scheduler groups",
        "resource_types": ["event-bus","rule","pipe","schedule-group"],
        "depends_on": ["iam","lambda","sqs","sns","kinesis","stepfunctions"],
        "depended_by": ["lambda","ecs","stepfunctions","codepipeline"],
        "shared_resource_types": ["event-bus"],
        "discover_fn": None,
    },
    "mq": {
        "label": "Amazon MQ Brokers + Configurations",
        "description": "ActiveMQ/RabbitMQ managed brokers",
        "resource_types": ["broker","configuration"],
        "depends_on": ["vpc","iam","kms"],
        "depended_by": ["lambda","ecs"],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Orchestration ─────────────────────────────────────────────────────────
    "stepfunctions": {
        "label": "Step Functions — State Machines + Activities",
        "description": "Standard and Express state machines, activities",
        "resource_types": ["stateMachine","activity"],
        "depends_on": ["iam","lambda","ecs","sqs","sns","dynamodb","s3",
                       "eventbridge"],
        "depended_by": ["codepipeline"],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Security / Identity ───────────────────────────────────────────────────
    "iam": {
        "label": "IAM Roles + Policies + Instance Profiles",
        "description": "Roles, managed policies, instance profiles (global)",
        "resource_types": ["role","policy","instance-profile","oidc-provider"],
        "depends_on": [],
        "depended_by": [
            "ec2","ecs","eks","lambda","rds","s3","kms","sqs","sns",
            "kinesis","glue","sagemaker","codebuild","codepipeline","backup",
        ],
        "shared_resource_types": ["role","policy"],
        "discover_fn": None,
    },
    "kms": {
        "label": "KMS Keys + Aliases + Key Policies",
        "description": "Customer-managed keys and aliases",
        "resource_types": ["key","alias"],
        "depends_on": ["iam"],
        "depended_by": [
            "ec2","rds","s3","dynamodb","sqs","sns","kinesis","efs","fsx",
            "secretsmanager","backup","elasticache","redshift","opensearch",
            "eks","sagemaker","glue",
        ],
        "shared_resource_types": ["key"],
        "discover_fn": None,
    },
    "secretsmanager": {
        "label": "Secrets Manager — Secrets",
        "description": "Managed secrets for DB credentials, API keys, etc.",
        "resource_types": ["secret"],
        "depends_on": ["kms","iam"],
        "depended_by": ["rds","ecs","eks","lambda","ec2"],
        "shared_resource_types": ["secret"],
        "discover_fn": None,
    },
    "acm": {
        "label": "ACM — TLS/SSL Certificates",
        "description": "Public and private TLS certificates",
        "resource_types": ["certificate"],
        "depends_on": ["iam"],
        "depended_by": ["elb","cloudfront","apigateway","apprunner"],
        "shared_resource_types": ["certificate"],
        "discover_fn": None,
    },
    "waf": {
        "label": "WAF v2 — Web ACLs + Rule Groups + IP Sets",
        "description": "Regional and global WAF web ACLs",
        "resource_types": ["webacl","rulegroup","ipset","regexpatternset",
                           "managed-rule-set"],
        "depends_on": ["iam"],
        "depended_by": ["cloudfront","elb","apigateway","apprunner","cognito"],
        "shared_resource_types": ["webacl"],
        "discover_fn": None,
    },
    "cognito": {
        "label": "Cognito — User Pools + Identity Pools",
        "description": "User pools, identity pools, app clients",
        "resource_types": ["userpool","identitypool"],
        "depends_on": ["iam","kms","lambda","ses"],
        "depended_by": ["apigateway","appsync","amplify"],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Analytics / ML ────────────────────────────────────────────────────────
    "glue": {
        "label": "Glue — Catalog + Crawlers + ETL Jobs",
        "description": "Data catalog, crawlers, ETL jobs, connections, workflows",
        "resource_types": ["database","table","crawler","job","workflow",
                           "trigger","connection","registry","schema"],
        "depends_on": ["s3","iam","kms","rds","redshift","dynamodb","kinesis","vpc"],
        "depended_by": ["athena","lakeformation","emr","quicksight","sagemaker"],
        "shared_resource_types": ["connection"],
        "discover_fn": None,
    },
    "athena": {
        "label": "Athena — Workgroups + Data Catalogs",
        "description": "Athena workgroups, prepared statements, data catalogs",
        "resource_types": ["workgroup","datacatalog","prepared-statement"],
        "depends_on": ["s3","glue","iam","kms"],
        "depended_by": ["quicksight","sagemaker"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "emr": {
        "label": "EMR — Clusters + Studios + Serverless",
        "description": "EMR clusters, studios, serverless applications",
        "resource_types": ["cluster","studio","serverless-application"],
        "depends_on": ["ec2","s3","iam","kms","vpc","glue"],
        "depended_by": ["glue","sagemaker"],
        "shared_resource_types": ["security-group"],
        "discover_fn": None,
    },
    "sagemaker": {
        "label": "SageMaker — Domains + Models + Endpoints + Pipelines",
        "description": "ML domains, notebooks, training jobs, models, endpoints, pipelines",
        "resource_types": ["domain","user-profile","space","notebook-instance",
                           "training-job","model","endpoint","pipeline",
                           "experiment","feature-group","model-package"],
        "depends_on": ["ec2","s3","iam","kms","vpc","ecr","efs","fsx","glue",
                       "athena","redshift","kinesis"],
        "depended_by": [],
        "shared_resource_types": ["security-group","volume"],
        "discover_fn": None,
    },
    "lakeformation": {
        "label": "Lake Formation — Data Lakes + Permissions",
        "description": "Data lake permissions, LF-tags, governed tables",
        "resource_types": ["data-lake","lf-tag"],
        "depends_on": ["s3","glue","iam","kms"],
        "depended_by": ["athena","redshift","emr","quicksight"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "quicksight": {
        "label": "QuickSight — Dashboards + Datasets + Analyses",
        "description": "BI dashboards, datasets, data sources, analyses, themes",
        "resource_types": ["dashboard","dataset","datasource","analysis","theme"],
        "depends_on": ["s3","athena","redshift","rds","glue","iam"],
        "depended_by": [],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── DevOps / CICD ─────────────────────────────────────────────────────────
    "codepipeline": {
        "label": "CodePipeline — Pipelines + Custom Actions",
        "description": "CICD pipelines and custom action types",
        "resource_types": ["pipeline","actiontype","webhook"],
        "depends_on": ["s3","iam","codecommit","codebuild","codedeploy","ecs",
                       "eks","lambda","cloudformation","eventbridge"],
        "depended_by": [],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "codebuild": {
        "label": "CodeBuild — Projects + Report Groups",
        "description": "Build projects, report groups, shared configurations",
        "resource_types": ["project","report-group"],
        "depends_on": ["s3","iam","ecr","vpc","kms","codecommit","secretsmanager"],
        "depended_by": ["codepipeline"],
        "shared_resource_types": ["security-group"],
        "discover_fn": None,
    },
    "codedeploy": {
        "label": "CodeDeploy — Applications + Deployment Groups",
        "description": "Applications, deployment groups, deployment configs",
        "resource_types": ["application","deploymentgroup","deploymentconfig"],
        "depends_on": ["ec2","ecs","lambda","iam","s3","elb","autoscaling"],
        "depended_by": ["codepipeline"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "codecommit": {
        "label": "CodeCommit — Repositories",
        "description": "Git repositories",
        "resource_types": ["repository"],
        "depends_on": ["iam","kms"],
        "depended_by": ["codebuild","codepipeline"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "cloudformation": {
        "label": "CloudFormation — Stacks + StackSets + Change Sets",
        "description": "IaC stacks, stack sets, change sets",
        "resource_types": ["stack","stack-set","change-set"],
        "depends_on": ["iam","s3","kms"],
        "depended_by": ["codepipeline","servicecatalog"],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Observability ─────────────────────────────────────────────────────────
    "cloudwatch": {
        "label": "CloudWatch — Alarms + Dashboards + Logs + Metrics",
        "description": "Alarms, dashboards, log groups/streams, metric filters, Contributor Insights",
        "resource_types": ["alarm","dashboard","log-group","metric-stream",
                           "insight-rule","composite-alarm"],
        "depends_on": ["iam","kms","sns","s3","lambda"],
        "depended_by": [
            "ec2","ecs","eks","lambda","rds","elb","autoscaling","kinesis",
            "sagemaker","apigateway","stepfunctions",
        ],
        "shared_resource_types": ["log-group","alarm"],
        "discover_fn": None,
    },
    "xray": {
        "label": "X-Ray — Groups + Sampling Rules",
        "description": "Distributed tracing groups and sampling rules",
        "resource_types": ["group","sampling-rule"],
        "depends_on": ["iam"],
        "depended_by": ["lambda","ecs","apigateway","sagemaker"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "cloudtrail": {
        "label": "CloudTrail — Trails + Event Data Stores",
        "description": "Audit trails and Lake event data stores",
        "resource_types": ["trail","event-data-store"],
        "depends_on": ["s3","kms","cloudwatch","sns"],
        "depended_by": ["securityhub","guardduty","config"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "config": {
        "label": "AWS Config — Rules + Conformance Packs + Aggregators",
        "description": "Config rules, conformance packs, remediation configurations",
        "resource_types": ["config-rule","conformance-pack","aggregator",
                           "remediation-configuration"],
        "depends_on": ["s3","iam","cloudtrail","sns"],
        "depended_by": ["securityhub","auditmanager"],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Security tooling ─────────────────────────────────────────────────────
    "guardduty": {
        "label": "GuardDuty — Detectors + Filters + Findings",
        "description": "Threat detection detectors and threat intel sets",
        "resource_types": ["detector","filter","ipset","threatintelset"],
        "depends_on": ["iam","s3","cloudtrail","vpc"],
        "depended_by": ["securityhub"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "securityhub": {
        "label": "Security Hub — Hubs + Standards + Insights",
        "description": "Central security findings aggregation",
        "resource_types": ["hub","standard","insight","action-target"],
        "depends_on": ["guardduty","config","inspector","macie","iam"],
        "depended_by": [],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "inspector": {
        "label": "Inspector v2 — Findings + Filters",
        "description": "Vulnerability scanning for EC2, ECR, Lambda",
        "resource_types": ["filter","finding"],
        "depends_on": ["ec2","ecr","lambda","iam"],
        "depended_by": ["securityhub"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "macie": {
        "label": "Macie — Sessions + Findings Filters",
        "description": "S3 data-classification findings",
        "resource_types": ["classification-job","findings-filter","member"],
        "depends_on": ["s3","iam","kms","cloudtrail"],
        "depended_by": ["securityhub"],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Front-end / App ───────────────────────────────────────────────────────
    "amplify": {
        "label": "Amplify — Apps + Branches + Domains",
        "description": "Full-stack web/mobile app hosting",
        "resource_types": ["app","branch","domain"],
        "depends_on": ["s3","cloudfront","apigateway","cognito","iam"],
        "depended_by": [],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "appsync": {
        "label": "AppSync — GraphQL APIs + Resolvers + Data Sources",
        "description": "Managed GraphQL APIs with real-time data",
        "resource_types": ["graphqlapi","datasource","resolver","function-configuration"],
        "depends_on": ["dynamodb","rds","lambda","iam","cognito","kms"],
        "depended_by": ["amplify"],
        "shared_resource_types": [],
        "discover_fn": None,
    },

    # ── Communication ─────────────────────────────────────────────────────────
    "ses": {
        "label": "SES — Identities + Templates + Configuration Sets",
        "description": "Email sending identities, templates, configuration sets",
        "resource_types": ["identity","template","configuration-set"],
        "depends_on": ["iam","kms","sns","s3"],
        "depended_by": ["cognito","pinpoint"],
        "shared_resource_types": [],
        "discover_fn": None,
    },
    "pinpoint": {
        "label": "Pinpoint — Apps + Campaigns + Journeys",
        "description": "Mobile/email engagement apps",
        "resource_types": ["app","segment","campaign","journey","template"],
        "depends_on": ["ses","sns","iam","kms","s3","kinesis"],
        "depended_by": [],
        "shared_resource_types": [],
        "discover_fn": None,
    },
}


# ══════════════════════════════════════════════════════════════════════════════
#  DEPENDENCY GRAPH ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class DependencyGraph:
    """
    Resolves transitive dependency chains from SERVICE_GRAPH.

    Features:
    - Forward resolution  (what does X depend on, recursively?)
    - Reverse resolution  (what services depend on X, recursively?)
    - Shared resource detection (resource types used by 2+ services)
    - Critical path analysis (services with the most dependents)
    - Impact blast-radius (if X goes down, which services are affected?)
    """

    def __init__(self, graph: dict[str, dict]) -> None:
        self._g = graph
        self._fwd: dict[str, set[str]] = {}   # service → direct depends_on
        self._rev: dict[str, set[str]] = {}   # service → direct depended_by
        self._build_index()

    def _build_index(self) -> None:
        for svc, meta in self._g.items():
            self._fwd[svc] = set(meta.get("depends_on", []))
            self._rev[svc] = set(meta.get("depended_by", []))
        # Reconcile: ensure reverse edges are symmetric
        for svc, deps in self._fwd.items():
            for dep in deps:
                if dep in self._rev:
                    self._rev[dep].add(svc)

    def transitive_deps(self, service: str) -> set[str]:
        """All services that *service* transitively depends on (upstream)."""
        return self._bfs(service, self._fwd)

    def transitive_consumers(self, service: str) -> set[str]:
        """All services that transitively consume *service* (downstream)."""
        return self._bfs(service, self._rev)

    def _bfs(self, start: str, adj: dict[str, set[str]]) -> set[str]:
        visited: set[str] = set()
        queue: deque[str] = deque([start])
        while queue:
            node = queue.popleft()
            for neighbour in adj.get(node, set()):
                if neighbour not in visited and neighbour != start:
                    visited.add(neighbour)
                    queue.append(neighbour)
        return visited

    def full_chain(self, service: str) -> dict[str, set[str]]:
        """Return dict with 'upstream' and 'downstream' sets."""
        return {
            "upstream":   self.transitive_deps(service),
            "downstream": self.transitive_consumers(service),
        }

    def blast_radius(self, service: str) -> set[str]:
        """Services that would be impacted if *service* became unavailable."""
        return self.transitive_consumers(service)

    def shared_resource_types(self) -> dict[str, list[str]]:
        """
        Returns resource_type → [list of services that use it].
        A resource type is 'shared' if len(services) >= 2.
        """
        rt_map: dict[str, list[str]] = defaultdict(list)
        for svc, meta in self._g.items():
            for rt in meta.get("shared_resource_types", []):
                rt_map[rt].append(svc)
        return {rt: svcs for rt, svcs in rt_map.items() if len(svcs) >= 2}

    def critical_services(self, top_n: int = 10) -> list[tuple[str, int]]:
        """Services ranked by number of downstream consumers (most critical first)."""
        scored = []
        for svc in self._g:
            score = len(self.transitive_consumers(svc))
            scored.append((svc, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_n]

    def services_in_chain(self, service: str) -> list[str]:
        """
        Returns the complete dependency chain for a service
        (upstream + service itself + downstream), sorted topologically.
        """
        chain = self.transitive_deps(service) | {service} | self.transitive_consumers(service)
        return sorted(chain)

    def all_services(self) -> list[str]:
        return sorted(self._g.keys())

    def meta(self, service: str) -> dict:
        return self._g.get(service, {})

    def direct_deps(self, service: str) -> set[str]:
        return self._fwd.get(service, set())

    def direct_consumers(self, service: str) -> set[str]:
        return self._rev.get(service, set())


# Singleton graph instance
GRAPH = DependencyGraph(SERVICE_GRAPH)


# ══════════════════════════════════════════════════════════════════════════════
#  UTILITY HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _log(level: str, msg: str, **extra) -> None:
    payload = json.dumps({"msg": msg, **extra})
    getattr(logger, level)(payload)


def input_non_empty(prompt_text: str, max_len: int = 256) -> str:
    while True:
        v = Prompt.ask(prompt_text).strip()
        if not v:
            console.print("[error]Input cannot be empty.[/error]"); continue
        if len(v) > max_len:
            console.print(f"[error]Input too long (max {max_len} chars).[/error]"); continue
        return v


def parse_selection(selection: str, items: list) -> list:
    selected: list = []
    seen: set = set()
    sel = selection.strip().lower()
    if sel == "all":
        return list(items)
    for part in sel.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            try:
                a, b = part.split("-", 1)
                for i in range(int(a), int(b) + 1):
                    if 1 <= i <= len(items):
                        item = items[i - 1]
                        if item not in seen:
                            selected.append(item)
                            seen.add(item)
            except ValueError:
                pass
        else:
            try:
                i = int(part)
                if 1 <= i <= len(items):
                    item = items[i - 1]
                    if item not in seen:
                        selected.append(item)
                        seen.add(item)
            except ValueError:
                for item in items:
                    if part in str(item).lower() and item not in seen:
                        selected.append(item)
                        seen.add(item)
    return selected


def choose_from_list(
    prompt_text: str,
    items: list[str],
    allow_all: bool = True,
    page_size: int = 50,
) -> list[str]:
    if not items:
        return []
    n = len(items)
    pages = math.ceil(n / page_size)
    for p in range(pages):
        start = p * page_size
        end = min((p + 1) * page_size, n)
        t = Table(show_header=True, header_style="bold blue", title=f"Page {p+1}/{pages}")
        t.add_column("No", width=6)
        t.add_column("Name")
        for idx in range(start, end):
            t.add_row(str(idx + 1), items[idx])
        console.print(t)
        if p < pages - 1 and not Confirm.ask("Show next page?"):
            break
    default = "all" if allow_all else ""
    hint = " (numbers like 1,3-5 or 'all')" if allow_all else " (numbers like 1,3-5)"
    choice = Prompt.ask(f"{prompt_text}{hint}", default=default)
    return parse_selection(choice, items)


def validate_tags_dict(tags: dict[str, str]) -> bool:
    forbidden_prefix = "aws:"
    for k, v in tags.items():
        if not k or not k.strip():
            console.print("[error]Tag key cannot be empty.[/error]"); return False
        if k.startswith(forbidden_prefix):
            console.print(f"[error]Tag key '{k}' uses reserved prefix 'aws:'[/error]"); return False
        if len(k) > MAX_TAG_KEY_LEN:
            console.print(f"[error]Tag key too long (max {MAX_TAG_KEY_LEN}): {k}[/error]"); return False
        v_str = str(v) if v is not None else ""
        if not v_str.strip():
            console.print(f"[error]Tag value for '{k}' cannot be empty.[/error]"); return False
        if len(v_str) > MAX_TAG_VALUE_LEN:
            console.print(f"[error]Tag value too long (max {MAX_TAG_VALUE_LEN}): {k}={v}[/error]"); return False
    return True


def collect_tags(prompt_prefix: str = "") -> dict[str, str]:
    tags: dict[str, str] = {}
    console.print(f"[info]{prompt_prefix}Enter tags (blank key to finish).[/info]")
    while True:
        k = Prompt.ask("  Tag Key (blank to finish)").strip()
        if not k:
            break
        v = input_non_empty(f"  Value for '{k}'", max_len=MAX_TAG_VALUE_LEN)
        tags[k] = v
    if not tags:
        console.print("[warn]No tags entered.[/warn]")
    return tags


# ══════════════════════════════════════════════════════════════════════════════
#  RETRY WRAPPER
# ══════════════════════════════════════════════════════════════════════════════

def _with_retry(fn, *args, **kwargs):
    retryable_codes = {
        "Throttling","ThrottlingException","RequestLimitExceeded",
        "ServiceUnavailable","InternalServerError","TooManyRequestsException",
    }
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return fn(*args, **kwargs)
        except botocore.exceptions.ClientError as exc:
            code = exc.response["Error"]["Code"]
            if code in retryable_codes and attempt < MAX_RETRIES:
                wait = BASE_BACKOFF_SEC * (2 ** (attempt - 1))
                console.print(f"[warn]Throttled ({code}), retrying in {wait:.1f}s ({attempt}/{MAX_RETRIES})…[/warn]")
                time.sleep(wait)
            else:
                raise
    return None


# ══════════════════════════════════════════════════════════════════════════════
#  AWS HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def get_regions() -> list[str]:
    try:
        ec2 = boto3.client("ec2")
        resp = _with_retry(ec2.describe_regions, AllRegions=False)
        return sorted(r["RegionName"] for r in resp.get("Regions", []))
    except Exception as exc:
        console.print(f"[error]Could not list regions: {exc}[/error]")
        return []


def scan_region_resources(region: str, tag_filters: list | None = None) -> list[dict]:
    client = boto3.client("resourcegroupstaggingapi", region_name=region)
    resources: list[dict] = []
    params: dict[str, Any] = {"ResourcesPerPage": 100}
    if tag_filters:
        params["TagFilters"] = tag_filters
    try:
        paginator = client.get_paginator("get_resources")
        for page in paginator.paginate(**params):
            for mapping in page.get("ResourceTagMappingList", []):
                arn = mapping.get("ResourceARN", "")
                tags = mapping.get("Tags", [])
                svc = arn.split(":")[2] if arn.count(":") >= 3 else "unknown"
                resources.append({"Arn": arn, "Tags": tags, "Service": svc})
    except botocore.exceptions.ClientError as exc:
        _log("warning","scan_failed", region=region, error=str(exc))
        console.print(f"[warn]Resource scan failed in {region}: {exc}[/warn]")
    return resources


def group_resources_by_service(resources: list[dict]) -> dict[str, list[dict]]:
    svc_map: dict[str, list[dict]] = {}
    for r in resources:
        svc = r.get("Service") or "unknown"
        svc_map.setdefault(svc, []).append(r)
    return svc_map


def _batch_call(fn, arn_list: list[str], extra_kwargs: dict, region: str, operation: str) -> None:
    for i in range(0, len(arn_list), BATCH_SIZE):
        batch = arn_list[i : i + BATCH_SIZE]
        try:
            _with_retry(fn, ResourceARNList=batch, **extra_kwargs)
            _log("info", operation, region=region, count=len(batch))
        except botocore.exceptions.ClientError as exc:
            _log("error", f"{operation}_failed", region=region, error=str(exc), arns=batch)
            console.print(f"[error]Failed {operation} in {region}: {exc}[/error]")


def tag_resources_by_arn(region: str, arn_tag_map: dict[str, dict]) -> None:
    client = boto3.client("resourcegroupstaggingapi", region_name=region)
    groups: dict[tuple, list[str]] = {}
    for arn, tags in arn_tag_map.items():
        key = tuple(sorted(tags.items()))
        groups.setdefault(key, []).append(arn)
    for key, arns in groups.items():
        tags_dict = dict(key)
        _batch_call(client.tag_resources, arns, {"Tags": tags_dict}, region,
                    f"tag_resources tags={tags_dict}")
        console.print(f"[success]Tagged {len(arns)} resource(s) in [bold]{region}[/bold] → {tags_dict}[/success]")


def untag_resources_by_arn(region: str, arn_keys_map: dict[str, list[str]]) -> None:
    client = boto3.client("resourcegroupstaggingapi", region_name=region)
    groups: dict[tuple, list[str]] = {}
    for arn, keys in arn_keys_map.items():
        gkey = tuple(sorted(keys))
        groups.setdefault(gkey, []).append(arn)
    for gkey, arns in groups.items():
        keys_list = list(gkey)
        _batch_call(client.untag_resources, arns, {"TagKeys": keys_list}, region,
                    f"untag_resources keys={keys_list}")
        console.print(f"[success]Removed tags {keys_list} from {len(arns)} resource(s) in [bold]{region}[/bold][/success]")


# ══════════════════════════════════════════════════════════════════════════════
#  BACKUP / RESTORE
# ══════════════════════════════════════════════════════════════════════════════

def _backup_filename(label: str) -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe = label.replace(" ", "_").replace("/", "-")[:40]
    return BACKUP_DIR / f"backup_{safe}_{ts}_{uuid.uuid4().hex[:8]}.json"


def save_backup(resources: list[dict], label: str = "untag") -> Path:
    path = _backup_filename(label)
    payload = {
        "schema_version": "1.0",
        "created_at": now_utc(),
        "label": label,
        "resource_count": len(resources),
        "resources": resources,
    }
    path.write_text(json.dumps(payload, indent=2, default=str))
    _log("info", "backup_saved", path=str(path), count=len(resources))
    console.print(f"[success]Backup saved → [bold]{path}[/bold][/success]")
    return path


def list_backups() -> list[Path]:
    return sorted(BACKUP_DIR.glob("backup_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)


def load_backup(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception as exc:
        console.print(f"[error]Cannot load backup {path}: {exc}[/error]")
        return {}


# ══════════════════════════════════════════════════════════════════════════════
#  DISPLAY HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def show_resources_table(
    resources: list[dict],
    proposed_tags: dict | None = None,
    title: str = "Resources",
) -> None:
    t = Table(show_header=True, header_style="bold magenta", title=title, show_lines=True)
    t.add_column("No", width=5)
    t.add_column("Service", width=14)
    t.add_column("Type", width=18)
    t.add_column("ARN")
    t.add_column("Existing Tags")
    if proposed_tags is not None:
        t.add_column("Will Change")

    for i, r in enumerate(resources, 1):
        existing = {tag["Key"]: tag.get("Value","") for tag in r.get("Tags",[])}
        existing_str = ", ".join(f"{k}={v}" for k, v in existing.items()) or "[dim]none[/dim]"
        rtype = r.get("ResourceType") or r.get("Service") or "-"
        row = [str(i), str(r.get("Service") or "-"), rtype, str(r.get("Arn") or "-"), existing_str]
        if proposed_tags is not None:
            to_change = {k: v for k, v in proposed_tags.items() if existing.get(k) != v}
            row.append(
                ", ".join(f"{k}={v}" for k, v in to_change.items())
                if to_change else "[green]No change needed[/green]"
            )
        t.add_row(*row)
    console.print(t)


def show_all_services() -> None:
    console.print(Panel("[title]All Available AWS Services[/title]"))
    choose_from_list("Review services (Enter to continue)", AWS_SERVICES, allow_all=False)
    console.print("[success]Service list complete.[/success]")


def _render_dep_tree(service: str, graph: DependencyGraph, max_depth: int = 3) -> Tree:
    """Render a Rich Tree for a service's dependency chain."""
    root = Tree(
        f"[bold magenta]{service}[/bold magenta] "
        f"[dim]({graph.meta(service).get('label','')})[/dim]"
    )
    upstream_node = root.add("[cyan]▲ Depends On (upstream)[/cyan]")
    for dep in sorted(graph.direct_deps(service)):
        branch = upstream_node.add(f"[cyan]{dep}[/cyan]")
        for dep2 in sorted(graph.direct_deps(dep)):
            branch.add(f"[dim]{dep2}[/dim]")
    downstream_node = root.add("[yellow]▼ Consumed By (downstream)[/yellow]")
    for consumer in sorted(graph.direct_consumers(service)):
        branch = downstream_node.add(f"[yellow]{consumer}[/yellow]")
        for c2 in sorted(graph.direct_consumers(consumer)):
            branch.add(f"[dim]{c2}[/dim]")
    return root


# ══════════════════════════════════════════════════════════════════════════════
#  POLICY HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def parse_policy_tags(policy_content: str, policy_type: str) -> dict[str, str]:
    try:
        doc = json.loads(policy_content)
        if policy_type == "SERVICE_CONTROL_POLICY":
            tags_info: dict[str, str] = {}
            for stmt in doc.get("Statement", []):
                cond = stmt.get("Condition", {})
                for k, v in cond.get("Null", {}).items():
                    if "aws:RequestTag/" in k and v == "true":
                        tags_info[k.split("/")[-1]] = "Required"
                for k, vals in cond.get("ForAllValues:StringNotEquals", {}).items():
                    if "aws:RequestTag/" in k:
                        tags_info[k.split("/")[-1]] = f"Allowed: {', '.join(vals)}"
            return tags_info
        elif policy_type == "TAG_POLICY":
            rules = doc.get("Rules", {})
            return {
                tag_key: (
                    f"Required, Allowed: {', '.join(rule.get('AllowedValues',[]))}"
                    if rule.get("AllowedValues")
                    else "Required (any value)"
                )
                for tag_key, rule in rules.items()
                if rule.get("TagKey", {}).get("@", {}).get("Required")
            }
    except json.JSONDecodeError:
        pass
    return {}


def list_existing_policies() -> None:
    org = boto3.client("organizations")
    for ptype, label in [
        ("SERVICE_CONTROL_POLICY","SCP Policies"),
        ("TAG_POLICY","Tag Policies"),
    ]:
        console.print(f"\n[bold cyan]{label}:[/bold cyan]")
        try:
            policies = org.list_policies(Filter=ptype).get("Policies",[])
            if not policies:
                console.print("[warn]No policies found.[/warn]"); continue
            t = Table(show_header=True, header_style="bold blue")
            t.add_column("Name")
            t.add_column("ID")
            t.add_column("Enforced Tags")
            for p in policies:
                pid = p["Id"]
                try:
                    content = org.describe_policy(PolicyId=pid)["Policy"]["Content"]
                    tags_str = (
                        ", ".join(f"{k}: {v}" for k, v in parse_policy_tags(content, ptype).items())
                        or "No tag enforcement"
                    )
                except Exception:
                    tags_str = "Unable to parse"
                t.add_row(p["Name"], pid, tags_str)
            console.print(t)
        except Exception as exc:
            console.print(f"[warn]Could not list {label}: {exc}[/warn]")


# ══════════════════════════════════════════════════════════════════════════════
#  DISCOVERY FUNCTIONS (one per service)
#  All return list[dict] with standard resource format.
# ══════════════════════════════════════════════════════════════════════════════

def _arn_builder(region: str, account_id: str, service_prefix: str, resource_type: str, resource_id: str) -> str:
    return f"arn:aws:{service_prefix}:{region}:{account_id}:{resource_type}/{resource_id}"


def _get_account_id() -> str:
    try:
        return boto3.client("sts").get_caller_identity()["Account"]
    except Exception:
        return "unknown"


def _discover_ec2_linked(region: str, instance_ids: list[str] | None = None) -> list[dict]:
    """Discover EC2 instances and all associated resources."""
    ec2 = boto3.client("ec2", region_name=region)
    account_id = _get_account_id()
    resources: list[dict] = []

    def _arn(rtype: str, rid: str) -> str:
        return _arn_builder(region, account_id, "ec2", rtype, rid)

    def _tags(tag_list: list) -> list[dict]:
        return [{"Key": t["Key"], "Value": t.get("Value","")} for t in (tag_list or [])]

    try:
        kwargs: dict[str, Any] = {}
        if instance_ids:
            kwargs["InstanceIds"] = instance_ids
        resp = _with_retry(ec2.describe_instances, **kwargs)
        for reservation in resp.get("Reservations", []):
            for inst in reservation.get("Instances", []):
                iid = inst["InstanceId"]
                state = inst.get("State", {}).get("Name", "")
                if state in ("terminated", "shutting-down"):
                    continue
                resources.append({
                    "Arn": _arn("instance", iid),
                    "Tags": _tags(inst.get("Tags", [])),
                    "Service": "ec2",
                    "ResourceType": "instance",
                    "ResourceId": iid,
                })
                # EBS Volumes
                for mapping in inst.get("BlockDeviceMappings", []):
                    vol_id = mapping.get("Ebs", {}).get("VolumeId")
                    if vol_id:
                        try:
                            vr = _with_retry(ec2.describe_volumes, VolumeIds=[vol_id])
                            for vol in vr.get("Volumes", []):
                                resources.append({
                                    "Arn": _arn("volume", vol_id),
                                    "Tags": _tags(vol.get("Tags", [])),
                                    "Service": "ec2",
                                    "ResourceType": "volume",
                                    "ResourceId": vol_id,
                                    "LinkedTo": iid,
                                    "SharedBy": ["ec2","sagemaker","eks","emr"],
                                })
                        except Exception:
                            pass
                # ENIs
                for eni in inst.get("NetworkInterfaces", []):
                    eni_id = eni.get("NetworkInterfaceId")
                    if eni_id:
                        resources.append({
                            "Arn": _arn("network-interface", eni_id),
                            "Tags": _tags(eni.get("TagSet", [])),
                            "Service": "ec2",
                            "ResourceType": "network-interface",
                            "ResourceId": eni_id,
                            "LinkedTo": iid,
                            "SharedBy": ["ec2","ecs","eks","lambda","rds"],
                        })
                    assoc = eni.get("Association", {})
                    alloc_id = assoc.get("AllocationId")
                    if alloc_id:
                        try:
                            eip_resp = _with_retry(ec2.describe_addresses, AllocationIds=[alloc_id])
                            for eip in eip_resp.get("Addresses", []):
                                resources.append({
                                    "Arn": _arn("elastic-ip", alloc_id),
                                    "Tags": _tags(eip.get("Tags", [])),
                                    "Service": "ec2",
                                    "ResourceType": "elastic-ip",
                                    "ResourceId": alloc_id,
                                    "LinkedTo": iid,
                                })
                        except Exception:
                            pass
                # Security Groups
                for sg in inst.get("SecurityGroups", []):
                    sg_id = sg.get("GroupId")
                    if sg_id:
                        try:
                            sgr = _with_retry(ec2.describe_security_groups, GroupIds=[sg_id])
                            for group in sgr.get("SecurityGroups", []):
                                resources.append({
                                    "Arn": _arn("security-group", sg_id),
                                    "Tags": _tags(group.get("Tags", [])),
                                    "Service": "ec2",
                                    "ResourceType": "security-group",
                                    "ResourceId": sg_id,
                                    "LinkedTo": iid,
                                    "SharedBy": ["ec2","ecs","eks","rds","lambda",
                                                  "elb","emr","sagemaker","codebuild"],
                                })
                        except Exception:
                            pass
                # Key Pairs
                kp = inst.get("KeyName")
                if kp:
                    try:
                        kpr = _with_retry(ec2.describe_key_pairs, KeyNames=[kp])
                        for pair in kpr.get("KeyPairs", []):
                            kid = pair.get("KeyPairId", kp)
                            resources.append({
                                "Arn": _arn("key-pair", kid),
                                "Tags": _tags(pair.get("Tags", [])),
                                "Service": "ec2",
                                "ResourceType": "key-pair",
                                "ResourceId": kid,
                                "LinkedTo": iid,
                            })
                    except Exception:
                        pass
                # Placement Groups
                pg = inst.get("Placement", {}).get("GroupName")
                if pg:
                    try:
                        pgr = _with_retry(ec2.describe_placement_groups, GroupNames=[pg])
                        for group in pgr.get("PlacementGroups", []):
                            pgid = group.get("GroupId", pg)
                            resources.append({
                                "Arn": _arn("placement-group", pgid),
                                "Tags": _tags(group.get("Tags", [])),
                                "Service": "ec2",
                                "ResourceType": "placement-group",
                                "ResourceId": pgid,
                                "LinkedTo": iid,
                            })
                    except Exception:
                        pass
                # AMIs (own account only)
                image_id = inst.get("ImageId")
                if image_id:
                    try:
                        imgr = _with_retry(ec2.describe_images, ImageIds=[image_id], Owners=["self"])
                        for img in imgr.get("Images", []):
                            resources.append({
                                "Arn": _arn("image", image_id),
                                "Tags": _tags(img.get("Tags", [])),
                                "Service": "ec2",
                                "ResourceType": "image",
                                "ResourceId": image_id,
                                "LinkedTo": iid,
                                "SharedBy": ["ec2","autoscaling"],
                            })
                    except Exception:
                        pass
    except botocore.exceptions.ClientError as exc:
        console.print(f"[warn]Could not describe instances in {region}: {exc}[/warn]")

    seen: set[str] = set()
    unique: list[dict] = []
    for r in resources:
        if r["Arn"] not in seen:
            seen.add(r["Arn"])
            unique.append(r)
    return unique


def _discover_vpc_linked(region: str) -> list[dict]:
    """Discover VPCs, subnets, route tables, gateways, endpoints."""
    ec2 = boto3.client("ec2", region_name=region)
    account_id = _get_account_id()
    resources: list[dict] = []

    def _arn(rtype: str, rid: str) -> str:
        return _arn_builder(region, account_id, "ec2", rtype, rid)

    def _tags(tag_list: list) -> list[dict]:
        return [{"Key": t["Key"], "Value": t.get("Value","")} for t in (tag_list or [])]

    try:
        # VPCs
        for vpc in _with_retry(ec2.describe_vpcs).get("Vpcs", []):
            resources.append({"Arn": _arn("vpc", vpc["VpcId"]), "Tags": _tags(vpc.get("Tags",[])),
                               "Service": "vpc", "ResourceType": "vpc", "ResourceId": vpc["VpcId"],
                               "SharedBy": ["ec2","ecs","eks","rds","elasticache","lambda","elb"]})
        # Subnets
        for sn in _with_retry(ec2.describe_subnets).get("Subnets", []):
            resources.append({"Arn": _arn("subnet", sn["SubnetId"]), "Tags": _tags(sn.get("Tags",[])),
                               "Service": "vpc", "ResourceType": "subnet", "ResourceId": sn["SubnetId"],
                               "SharedBy": ["ec2","ecs","eks","rds","elasticache","lambda","elb"]})
        # Internet Gateways
        for igw in _with_retry(ec2.describe_internet_gateways).get("InternetGateways", []):
            resources.append({"Arn": _arn("internet-gateway", igw["InternetGatewayId"]),
                               "Tags": _tags(igw.get("Tags",[])), "Service": "vpc",
                               "ResourceType": "internet-gateway", "ResourceId": igw["InternetGatewayId"]})
        # NAT Gateways
        for ngw in _with_retry(ec2.describe_nat_gateways).get("NatGateways", []):
            if ngw.get("State") == "deleted":
                continue
            resources.append({"Arn": _arn("nat-gateway", ngw["NatGatewayId"]),
                               "Tags": _tags(ngw.get("Tags",[])), "Service": "vpc",
                               "ResourceType": "nat-gateway", "ResourceId": ngw["NatGatewayId"]})
        # Route Tables
        for rt in _with_retry(ec2.describe_route_tables).get("RouteTables", []):
            resources.append({"Arn": _arn("route-table", rt["RouteTableId"]),
                               "Tags": _tags(rt.get("Tags",[])), "Service": "vpc",
                               "ResourceType": "route-table", "ResourceId": rt["RouteTableId"],
                               "SharedBy": ["ec2","ecs","eks","rds","lambda"]})
    except Exception as exc:
        console.print(f"[warn]VPC discovery failed in {region}: {exc}[/warn]")

    return resources


def _discover_elb_linked(region: str) -> list[dict]:
    resources: list[dict] = []
    try:
        elbv2 = boto3.client("elbv2", region_name=region)
        lbs = _with_retry(elbv2.describe_load_balancers).get("LoadBalancers", [])
        for lb in lbs:
            arn = lb["LoadBalancerArn"]
            try:
                tr = _with_retry(elbv2.describe_tags, ResourceArns=[arn])
                tags = tr["TagDescriptions"][0].get("Tags",[]) if tr.get("TagDescriptions") else []
            except Exception:
                tags = []
            resources.append({"Arn": arn, "Tags": tags, "Service": "elasticloadbalancing",
                               "ResourceType": "load-balancer",
                               "SharedBy": ["ec2","ecs","eks","autoscaling","apigateway"]})
        tgs = _with_retry(elbv2.describe_target_groups).get("TargetGroups", [])
        for tg in tgs:
            arn = tg["TargetGroupArn"]
            try:
                tr = _with_retry(elbv2.describe_tags, ResourceArns=[arn])
                tags = tr["TagDescriptions"][0].get("Tags",[]) if tr.get("TagDescriptions") else []
            except Exception:
                tags = []
            resources.append({"Arn": arn, "Tags": tags, "Service": "elasticloadbalancing",
                               "ResourceType": "target-group"})
    except Exception as exc:
        console.print(f"[warn]ELB discovery failed in {region}: {exc}[/warn]")
    return resources


def _discover_rds_linked(region: str) -> list[dict]:
    resources: list[dict] = []
    rds = boto3.client("rds", region_name=region)
    try:
        for db in _with_retry(rds.describe_db_instances).get("DBInstances", []):
            resources.append({"Arn": db["DBInstanceArn"], "Tags": db.get("TagList",[]),
                               "Service": "rds", "ResourceType": "db-instance"})
        for snap in _with_retry(rds.describe_db_snapshots, SnapshotType="manual").get("DBSnapshots", []):
            resources.append({"Arn": snap["DBSnapshotArn"], "Tags": snap.get("TagList",[]),
                               "Service": "rds", "ResourceType": "db-snapshot"})
        for pg in _with_retry(rds.describe_db_parameter_groups).get("DBParameterGroups", []):
            if pg["DBParameterGroupName"].startswith("default"):
                continue
            resources.append({"Arn": pg["DBParameterGroupArn"], "Tags": [],
                               "Service": "rds", "ResourceType": "db-parameter-group",
                               "SharedBy": ["rds","aurora"]})
        for sg in _with_retry(rds.describe_db_subnet_groups).get("DBSubnetGroups", []):
            if sg["DBSubnetGroupName"].startswith("default"):
                continue
            resources.append({"Arn": sg["DBSubnetGroupArn"], "Tags": sg.get("Tags",[]),
                               "Service": "rds", "ResourceType": "db-subnet-group",
                               "SharedBy": ["rds","aurora","elasticache","redshift"]})
    except Exception as exc:
        console.print(f"[warn]RDS discovery failed in {region}: {exc}[/warn]")
    return resources


def _discover_ecs_linked(region: str) -> list[dict]:
    resources: list[dict] = []
    ecs = boto3.client("ecs", region_name=region)
    try:
        cluster_arns: list[str] = []
        paginator = ecs.get_paginator("list_clusters")
        for page in paginator.paginate():
            cluster_arns.extend(page.get("clusterArns", []))
        if cluster_arns:
            for chunk in [cluster_arns[i:i+10] for i in range(0, len(cluster_arns), 10)]:
                desc = _with_retry(ecs.describe_clusters, clusters=chunk, include=["TAGS"])
                for c in desc.get("clusters", []):
                    resources.append({"Arn": c["clusterArn"], "Tags": c.get("tags",[]),
                                       "Service": "ecs", "ResourceType": "cluster"})
                    # Services in cluster
                    svc_arns: list[str] = []
                    sp = ecs.get_paginator("list_services")
                    for spage in sp.paginate(cluster=c["clusterArn"]):
                        svc_arns.extend(spage.get("serviceArns", []))
                    for sc in [svc_arns[i:i+10] for i in range(0, len(svc_arns), 10)]:
                        sd = _with_retry(ecs.describe_services, cluster=c["clusterArn"],
                                         services=sc, include=["TAGS"])
                        for svc in sd.get("services", []):
                            resources.append({"Arn": svc["serviceArn"], "Tags": svc.get("tags",[]),
                                               "Service": "ecs", "ResourceType": "service",
                                               "LinkedTo": c["clusterArn"]})
        # Task definitions
        td_arns: list[str] = []
        tp = ecs.get_paginator("list_task_definitions")
        for tpage in tp.paginate(status="ACTIVE"):
            td_arns.extend(tpage.get("taskDefinitionArns", []))
        for td_arn in td_arns[:20]:  # cap to avoid excessive API calls
            td = _with_retry(ecs.describe_task_definition, taskDefinition=td_arn, include=["TAGS"])
            resources.append({"Arn": td_arn, "Tags": td.get("tags",[]),
                               "Service": "ecs", "ResourceType": "task-definition"})
    except Exception as exc:
        console.print(f"[warn]ECS discovery failed in {region}: {exc}[/warn]")
    return resources


def _discover_eks_linked(region: str) -> list[dict]:
    resources: list[dict] = []
    eks = boto3.client("eks", region_name=region)
    try:
        clusters = _with_retry(eks.list_clusters).get("clusters", [])
        for name in clusters:
            c = _with_retry(eks.describe_cluster, name=name).get("cluster", {})
            resources.append({"Arn": c.get("arn",""), "Tags": [{"Key": k, "Value": v}
                               for k, v in c.get("tags",{}).items()],
                               "Service": "eks", "ResourceType": "cluster"})
            # Node groups
            ngs = _with_retry(eks.list_nodegroups, clusterName=name).get("nodegroups", [])
            for ng in ngs:
                ngd = _with_retry(eks.describe_nodegroup, clusterName=name, nodegroupName=ng).get("nodegroup", {})
                resources.append({"Arn": ngd.get("nodegroupArn",""),
                                   "Tags": [{"Key": k, "Value": v} for k, v in ngd.get("tags",{}).items()],
                                   "Service": "eks", "ResourceType": "nodegroup",
                                   "LinkedTo": c.get("arn","")})
    except Exception as exc:
        console.print(f"[warn]EKS discovery failed in {region}: {exc}[/warn]")
    return resources


def _discover_lambda_linked(region: str) -> list[dict]:
    resources: list[dict] = []
    fn_client = boto3.client("lambda", region_name=region)
    try:
        paginator = fn_client.get_paginator("list_functions")
        for page in paginator.paginate():
            for fn in page.get("Functions", []):
                arn = fn["FunctionArn"]
                try:
                    tags_resp = _with_retry(fn_client.list_tags, Resource=arn)
                    tags = [{"Key": k, "Value": v} for k, v in tags_resp.get("Tags",{}).items()]
                except Exception:
                    tags = []
                resources.append({"Arn": arn, "Tags": tags, "Service": "lambda",
                                   "ResourceType": "function"})
        # Layers
        layer_paginator = fn_client.get_paginator("list_layers")
        for page in layer_paginator.paginate():
            for layer in page.get("Layers", []):
                resources.append({"Arn": layer["LayerArn"], "Tags": [],
                                   "Service": "lambda", "ResourceType": "layer"})
    except Exception as exc:
        console.print(f"[warn]Lambda discovery failed in {region}: {exc}[/warn]")
    return resources


def _discover_autoscaling_linked(region: str) -> list[dict]:
    resources: list[dict] = []
    asg_client = boto3.client("autoscaling", region_name=region)
    account_id = _get_account_id()
    try:
        paginator = asg_client.get_paginator("describe_auto_scaling_groups")
        for page in paginator.paginate():
            for asg in page.get("AutoScalingGroups", []):
                arn = asg.get("AutoScalingGroupARN",
                              f"arn:aws:autoscaling:{region}:{account_id}:"
                              f"autoScalingGroup::{asg['AutoScalingGroupName']}")
                tags = [{"Key": t["Key"], "Value": t.get("Value","")} for t in asg.get("Tags",[])]
                resources.append({"Arn": arn, "Tags": tags, "Service": "autoscaling",
                                   "ResourceType": "auto-scaling-group"})
        # Launch Configurations
        lc_paginator = asg_client.get_paginator("describe_launch_configurations")
        for page in lc_paginator.paginate():
            for lc in page.get("LaunchConfigurations", []):
                resources.append({
                    "Arn": lc.get("LaunchConfigurationARN",""),
                    "Tags": [],
                    "Service": "autoscaling",
                    "ResourceType": "launch-configuration",
                })
    except Exception as exc:
        console.print(f"[warn]AutoScaling discovery failed in {region}: {exc}[/warn]")
    return resources


# Map discover_fn name → callable
_DISCOVER_FN_MAP: dict[str, Any] = {
    "_discover_ec2_linked":         _discover_ec2_linked,
    "_discover_vpc_linked":         _discover_vpc_linked,
    "_discover_elb_linked":         _discover_elb_linked,
    "_discover_rds_linked":         _discover_rds_linked,
    "_discover_ecs_linked":         _discover_ecs_linked,
    "_discover_eks_linked":         _discover_eks_linked,
    "_discover_lambda_linked":      _discover_lambda_linked,
    "_discover_autoscaling_linked": _discover_autoscaling_linked,
}


def discover_service_resources(service: str, region: str, **kwargs) -> list[dict]:
    """
    Dynamic dispatch: call the registered discovery function for *service*,
    falling back to the generic ResourceGroupsTaggingAPI scan.
    """
    meta = GRAPH.meta(service)
    fn_name = meta.get("discover_fn")
    if fn_name and fn_name in _DISCOVER_FN_MAP:
        fn = _DISCOVER_FN_MAP[fn_name]
        try:
            return fn(region, **kwargs)
        except Exception as exc:
            _log("warning", "discovery_fn_failed", service=service, region=region, error=str(exc))
            console.print(f"[warn]Discovery function for {service} failed: {exc}. Falling back to tag scan.[/warn]")
    # Fallback: generic scan filtered by service name
    all_res = scan_region_resources(region)
    return [r for r in all_res if r.get("Service") == service]


def discover_chain_resources(chain_services: list[str], region: str) -> list[dict]:
    """
    Discover resources for a list of services, deduplicating by ARN and
    annotating each resource with which services reference it.
    """
    arn_resource: dict[str, dict] = {}
    arn_consumers: dict[str, set[str]] = defaultdict(set)

    for svc in chain_services:
        console.print(f"  [dim]Discovering {svc}…[/dim]")
        try:
            resources = discover_service_resources(svc, region)
            for r in resources:
                arn = r.get("Arn","")
                if not arn:
                    continue
                if arn not in arn_resource:
                    arn_resource[arn] = r
                arn_consumers[arn].add(svc)
                # Merge existing SharedBy hints from the resource itself
                for shared_svc in r.get("SharedBy", []):
                    arn_consumers[arn].add(shared_svc)
        except Exception as exc:
            console.print(f"[warn]Chain discovery failed for {svc} in {region}: {exc}[/warn]")

    # Annotate each resource with its consumer set
    result: list[dict] = []
    for arn, r in arn_resource.items():
        r = dict(r)  # shallow copy
        r["ConsumedBy"] = sorted(arn_consumers[arn])
        result.append(r)

    return result


# ══════════════════════════════════════════════════════════════════════════════
#  SHARED HELPERS (tagging logic)
# ══════════════════════════════════════════════════════════════════════════════

def _has_missing_tags(resource: dict, tags: dict[str, str]) -> bool:
    existing = {t["Key"]: t.get("Value","") for t in resource.get("Tags",[])}
    return any(existing.get(k) != v for k, v in tags.items())


def _build_arn_tag_map(resources: list[dict], tags: dict[str, str]) -> dict[str, dict]:
    arn_map: dict[str, dict] = {}
    for r in resources:
        arn = r.get("Arn")
        if not arn:
            continue
        existing = {t["Key"]: t.get("Value","") for t in r.get("Tags",[])}
        to_apply = {k: v for k, v in tags.items() if existing.get(k) != v}
        if to_apply:
            arn_map[arn] = to_apply
    return arn_map


def _build_arn_keys_map(resources: list[dict], tag_keys: list[str]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for r in resources:
        arn = r.get("Arn")
        if not arn:
            continue
        existing_keys = {t["Key"] for t in r.get("Tags",[])}
        keys = [k for k in tag_keys if k in existing_keys]
        if keys:
            result[arn] = keys
    return result


def _export_prompt(resources: list[dict], default_name: str = "export") -> None:
    console.print("\n[bold]Export options:[/bold]")
    console.print("1. JSON  2. CSV  3. No export")
    ec = Prompt.ask("Choice", choices=["1","2","3"], default="3")
    if ec == "3":
        return
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    if ec == "1":
        fname = Prompt.ask("Filename", default=f"{default_name}_{ts}.json")
        try:
            Path(fname).write_text(json.dumps(resources, indent=2, default=str))
            console.print(f"[success]Exported JSON → {fname}[/success]")
        except Exception as exc:
            console.print(f"[error]Export failed: {exc}[/error]")
    elif ec == "2":
        fname = Prompt.ask("Filename", default=f"{default_name}_{ts}.csv")
        try:
            with open(fname, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Region","Service","ResourceType","ARN","Tags","ConsumedBy","SharedBy"])
                for r in resources:
                    tags_str = "; ".join(f"{t['Key']}={t.get('Value','')}" for t in r.get("Tags",[]))
                    writer.writerow([
                        r.get("Region",""), r.get("Service",""), r.get("ResourceType",""),
                        r.get("Arn",""), tags_str,
                        "|".join(r.get("ConsumedBy",[])), "|".join(r.get("SharedBy",[])),
                    ])
            console.print(f"[success]Exported CSV → {fname}[/success]")
        except Exception as exc:
            console.print(f"[error]Export failed: {exc}[/error]")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 1  – Auto tag: all services, all regions
# ══════════════════════════════════════════════════════════════════════════════

def mode_auto_all_regions_all_services() -> None:
    console.print(Panel("[title]Mode 1 — Automatic Tagging: All Services, All Regions[/title]"))
    regions = get_regions()
    if not regions:
        console.print("[error]No regions returned.[/error]"); return
    tags = collect_tags()
    if not tags or not validate_tags_dict(tags):
        return
    dry_run = Confirm.ask("Dry run? (preview only, no changes made)", default=False)
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), BarColumn(), console=console) as progress:
        task = progress.add_task("Scanning regions…", total=len(regions))
        for region in regions:
            progress.update(task, description=f"Processing {region}")
            try:
                resources = scan_region_resources(region)
                if not resources:
                    progress.advance(task); continue
                arn_map = _build_arn_tag_map(resources, tags)
                if not arn_map:
                    console.print(f"[dim]All resources in {region} already compliant.[/dim]")
                    progress.advance(task); continue
                console.print(f"[info]{region}: {len(arn_map)} resource(s) to tag.[/info]")
                if dry_run:
                    console.print(f"[warn][DRY RUN] Would tag {len(arn_map)} resource(s) in {region}.[/warn]")
                else:
                    if Confirm.ask(f"Apply tags to {len(arn_map)} resource(s) in {region}?"):
                        tag_resources_by_arn(region, arn_map)
            except Exception as exc:
                console.print(f"[error]Error in region {region}: {exc}[/error]")
                _log("error","region_failed", region=region, error=str(exc))
            progress.advance(task)
    console.print("[success]Auto-tagging (all regions) complete.[/success]")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 2  – Create SCP + Tag Policy
# ══════════════════════════════════════════════════════════════════════════════

def mode_create_scp_tag_policy() -> None:
    console.print(Panel("[title]Mode 2 — SCP & Tag Policy Management[/title]"))
    console.print("1. Create SCP Policy\n2. Create Tag Policy\n3. List Existing Policies")
    choice = Prompt.ask("Enter choice", choices=["1","2","3"])
    if choice == "3":
        list_existing_policies(); return

    org = boto3.client("organizations")

    if choice == "1":
        name = input_non_empty("Enter SCP policy name", max_len=128)
        try:
            existing = org.list_policies(Filter="SERVICE_CONTROL_POLICY").get("Policies",[])
            if any(p["Name"] == name for p in existing):
                console.print(f"[error]SCP '{name}' already exists.[/error]"); return
        except Exception:
            pass
        tag_key = input_non_empty("Mandatory tag key (e.g. Environment)")
        raw_vals = Prompt.ask("Allowed values (comma-separated, or '*' for any)").strip()
        allowed = [v.strip() for v in raw_vals.split(",") if v.strip()]
        stmts = [{"Sid":"DenyIfMissing","Effect":"Deny","Action":"*","Resource":"*",
                  "Condition":{"Null":{f"aws:RequestTag/{tag_key}":"true"}}}]
        if allowed and "*" not in allowed:
            stmts.append({"Sid":"DenyIfBadValue","Effect":"Deny","Action":"*","Resource":"*",
                          "Condition":{"ForAllValues:StringNotEquals":{f"aws:RequestTag/{tag_key}":allowed}}})
        doc = {"Version":"2012-10-17","Statement":stmts}
        try:
            resp = org.create_policy(Content=json.dumps(doc), Description=f"Require {tag_key}",
                                     Name=name, Type="SERVICE_CONTROL_POLICY")
            pid = resp["Policy"]["PolicySummary"]["Id"]
            console.print(f"[success]SCP '{name}' created (ID: {pid})[/success]")
            _log("info","scp_created", name=name, id=pid)
        except botocore.exceptions.ClientError as exc:
            console.print(f"[error]SCP creation failed: {exc}[/error]")
    elif choice == "2":
        name = input_non_empty("Enter Tag Policy name", max_len=128)
        tag_key = input_non_empty("Enforced tag key")
        raw_vals = Prompt.ask("Allowed values (comma-separated, or '*' for any)").strip()
        allowed = [v.strip() for v in raw_vals.split(",") if v.strip()]
        rule: dict[str, Any] = {"TagKey":{"@":{"Required":True}}}
        if allowed and "*" not in allowed:
            rule["AllowedValues"] = allowed
        try:
            resp = org.create_policy(Content=json.dumps({"Rules":{tag_key:rule}}),
                                     Description=f"Tag policy for {tag_key}",
                                     Name=name, Type="TAG_POLICY")
            pid = resp["Policy"]["PolicySummary"]["Id"]
            console.print(f"[success]Tag Policy '{name}' created (ID: {pid})[/success]")
            _log("info","tag_policy_created", name=name, id=pid)
        except botocore.exceptions.ClientError as exc:
            console.print(f"[error]Tag Policy creation failed: {exc}[/error]")
    console.print("[warn]Note: Policy created but NOT attached. Attach via Console or API.[/warn]")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 3  – Manual Interactive Tagging
# ══════════════════════════════════════════════════════════════════════════════

def mode_manual_tagging() -> None:
    console.print(Panel("[title]Mode 3 — Manual Interactive Tagging[/title]"))
    all_svcs = GRAPH.all_services() + [s for s in AWS_SERVICES if s not in GRAPH.all_services()]
    svc_list = choose_from_list("Select a service", all_svcs, allow_all=False)
    if not svc_list:
        console.print("[error]No service selected.[/error]"); return
    service = svc_list[0]

    # Show dependency info
    meta = GRAPH.meta(service)
    if meta:
        console.print(_render_dep_tree(service, GRAPH))

    regions = get_regions()
    region = Prompt.ask("Region", default=regions[0] if regions else "us-east-1")

    console.print(f"[info]Scanning {region}…[/info]")
    resources = discover_service_resources(service, region)
    if not resources:
        console.print(f"[warn]No resources for '{service}' in {region}.[/warn]"); return

    tags = collect_tags()
    if not tags or not validate_tags_dict(tags):
        return

    show_resources_table(resources, proposed_tags=tags, title=f"{service} resources in {region}")
    selection = Prompt.ask("Resource numbers (comma/ranges) or 'all'", default="all")
    chosen = parse_selection(selection, resources)
    if not chosen:
        console.print("[error]Nothing selected.[/error]"); return

    arn_map = _build_arn_tag_map(chosen, tags)
    if not arn_map:
        console.print("[success]All selected resources already compliant.[/success]"); return

    dry_run = Confirm.ask("Dry run?", default=False)
    if dry_run:
        console.print(f"[warn][DRY RUN] Would tag {len(arn_map)} resource(s).[/warn]"); return
    if Confirm.ask(f"Apply tags to {len(arn_map)} resource(s)?"):
        tag_resources_by_arn(region, arn_map)
        console.print("[success]Manual tagging done.[/success]")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 4  – Auto tag: region-wise
# ══════════════════════════════════════════════════════════════════════════════

def mode_auto_regionwise() -> None:
    console.print(Panel("[title]Mode 4 — Automatic Tagging: Region-wise Selection[/title]"))
    regions = get_regions()
    chosen_regions = choose_from_list("Select region(s)", regions, allow_all=True)
    if not chosen_regions:
        console.print("[error]No regions selected.[/error]"); return
    services = choose_from_list("Select service(s) (or 'all')", AWS_SERVICES, allow_all=True)
    if not services:
        console.print("[error]No services selected.[/error]"); return
    tags = collect_tags()
    if not tags or not validate_tags_dict(tags):
        return
    dry_run = Confirm.ask("Dry run?", default=False)
    for region in chosen_regions:
        console.print(f"\n[info]Scanning {region}…[/info]")
        try:
            resources = scan_region_resources(region)
            filtered = [r for r in resources if r.get("Service") in services]
            if not filtered:
                console.print(f"[warn]No matching resources in {region}.[/warn]"); continue
            show_resources_table(filtered, proposed_tags=tags, title=f"{region} — filtered resources")
            arn_map = _build_arn_tag_map(filtered, tags)
            if not arn_map:
                console.print(f"[success]{region}: all already compliant.[/success]"); continue
            if dry_run:
                console.print(f"[warn][DRY RUN] Would tag {len(arn_map)} in {region}.[/warn]"); continue
            if Confirm.ask(f"Apply tags to {len(arn_map)} resource(s) in {region}?"):
                tag_resources_by_arn(region, arn_map)
        except Exception as exc:
            console.print(f"[error]Error in {region}: {exc}[/error]")
            _log("error","region_failed", region=region, error=str(exc))
    console.print("[success]Region-wise tagging complete.[/success]")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 5  – List Tagged Resources
# ══════════════════════════════════════════════════════════════════════════════

def mode_list_tagged_resources() -> None:
    console.print(Panel("[title]Mode 5 — List Tagged Resources[/title]"))
    console.print("1. Search by tag key + value\n2. Search by tag key only\n3. List all resources with tags")
    choice = Prompt.ask("Choice", choices=["1","2","3"])
    regions = get_regions()
    chosen_regions = choose_from_list("Select region(s)", regions, allow_all=True)
    if not chosen_regions:
        console.print("[error]No regions selected.[/error]"); return
    tag_filters = None
    if choice == "1":
        key = input_non_empty("Tag key")
        vals = input_non_empty("Tag value(s) (comma-separated)")
        tag_filters = [{"Key": key, "Values": [v.strip() for v in vals.split(",") if v.strip()]}]
    elif choice == "2":
        key = input_non_empty("Tag key")
        tag_filters = [{"Key": key, "Values": []}]
    all_resources: list[dict] = []
    for region in chosen_regions:
        console.print(f"[dim]Scanning {region}…[/dim]")
        rs = scan_region_resources(region, tag_filters=tag_filters)
        for r in rs:
            r["Region"] = region
        all_resources.extend(rs)
    if not all_resources:
        console.print("[warn]No resources found.[/warn]"); return
    console.print(f"[success]Found {len(all_resources)} resource(s).[/success]")
    by_svc = group_resources_by_service(all_resources)
    t = Table(show_header=True, header_style="bold blue", title="Summary by Service")
    t.add_column("Service", width=20)
    t.add_column("Count", justify="right")
    for svc, rs in sorted(by_svc.items()):
        t.add_row(svc, str(len(rs)))
    console.print(t)
    if Confirm.ask("Show detailed list?"):
        dt = Table(show_header=True, header_style="bold magenta", title="Detailed Resources", show_lines=True)
        dt.add_column("Region", width=14)
        dt.add_column("Service", width=14)
        dt.add_column("ARN")
        dt.add_column("Tags")
        for r in all_resources:
            tags_str = ", ".join(f"{t['Key']}={t.get('Value','')}" for t in r.get("Tags",[])) or "-"
            dt.add_row(r.get("Region","-"), str(r.get("Service","-")), str(r.get("Arn","-")), tags_str)
        console.print(dt)
    _export_prompt(all_resources, default_name="tagged_resources")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 6  – Untag Resources  (with mandatory backup)
# ══════════════════════════════════════════════════════════════════════════════

def mode_untag_resources() -> None:
    console.print(Panel("[title]Mode 6 — Untag Resources (backup created automatically)[/title]"))
    console.print("1. Automatic — remove from all matching resources\n2. Interactive — choose resources manually")
    choice = Prompt.ask("Choice", choices=["1","2"])
    regions = get_regions()
    chosen_regions = choose_from_list("Select region(s)", regions, allow_all=True)
    if not chosen_regions:
        console.print("[error]No regions selected.[/error]"); return
    tag_keys: list[str] = []
    console.print("[info]Enter tag keys to remove.[/info]")
    while True:
        k = Prompt.ask("  Tag key to remove (blank to finish)").strip()
        if not k:
            break
        tag_keys.append(k)
    if not tag_keys:
        console.print("[warn]No keys provided.[/warn]"); return
    dry_run = Confirm.ask("Dry run?", default=False)
    if choice == "1":
        services = choose_from_list("Select service(s)", AWS_SERVICES, allow_all=True)
        if not services:
            console.print("[error]No services selected.[/error]"); return
        for region in chosen_regions:
            console.print(f"\n[info]Scanning {region}…[/info]")
            try:
                resources = scan_region_resources(region)
                filtered = [r for r in resources if r.get("Service") in services
                            and any(t["Key"] in tag_keys for t in r.get("Tags",[]))]
                if not filtered:
                    console.print(f"[warn]No matching resources in {region}.[/warn]"); continue
                if not dry_run:
                    save_backup(filtered, label=f"untag_auto_{region}")
                arn_keys_map = _build_arn_keys_map(filtered, tag_keys)
                if dry_run:
                    console.print(f"[warn][DRY RUN] Would untag {len(arn_keys_map)} resource(s) in {region}.[/warn]"); continue
                if Confirm.ask(f"Remove tags from {len(arn_keys_map)} resource(s) in {region}?"):
                    untag_resources_by_arn(region, arn_keys_map)
            except Exception as exc:
                console.print(f"[error]Error in {region}: {exc}[/error]")
    elif choice == "2":
        svc_list = choose_from_list("Select a service", AWS_SERVICES, allow_all=False)
        if not svc_list:
            console.print("[error]No service selected.[/error]"); return
        service = svc_list[0]
        region = Prompt.ask("Region", default=chosen_regions[0])
        resources = scan_region_resources(region)
        svc_resources = [r for r in resources if r.get("Service") == service
                         and any(t["Key"] in tag_keys for t in r.get("Tags",[]))]
        if not svc_resources:
            console.print(f"[warn]No matching resources.[/warn]"); return
        show_resources_table(svc_resources, title=f"{service} — resources with tags to remove")
        selection = Prompt.ask("Resource numbers or 'all'", default="all")
        chosen = parse_selection(selection, svc_resources)
        if not chosen:
            console.print("[error]Nothing selected.[/error]"); return
        if not dry_run:
            save_backup(chosen, label=f"untag_manual_{service}_{region}")
        arn_keys_map = _build_arn_keys_map(chosen, tag_keys)
        if not arn_keys_map:
            console.print("[success]Nothing to untag.[/success]"); return
        if dry_run:
            console.print(f"[warn][DRY RUN] Would untag {len(arn_keys_map)} resource(s).[/warn]"); return
        if Confirm.ask(f"Remove tags from {len(arn_keys_map)} resource(s)?"):
            untag_resources_by_arn(region, arn_keys_map)
    console.print("[success]Untag operation complete.[/success]")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 8  – Tagging Status Overview
# ══════════════════════════════════════════════════════════════════════════════

def mode_show_tagging_status() -> None:
    console.print(Panel("[title]Mode 8 — Tagging Status Overview[/title]"))
    regions = get_regions()
    chosen_regions = choose_from_list("Select region(s)", regions, allow_all=True)
    if not chosen_regions:
        console.print("[error]No regions selected.[/error]"); return
    tag_key_filter: str | None = None
    if Confirm.ask("Filter by a specific tag key?"):
        tag_key_filter = input_non_empty("Tag key to check")
    all_resources: list[dict] = []
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as prog:
        task = prog.add_task("Scanning…", total=len(chosen_regions))
        for region in chosen_regions:
            prog.update(task, description=f"Scanning {region}")
            rs = scan_region_resources(region)
            for r in rs:
                r["Region"] = region
            all_resources.extend(rs)
            prog.advance(task)
    if not all_resources:
        console.print("[warn]No resources found.[/warn]"); return
    by_svc = group_resources_by_service(all_resources)
    stats: list[dict] = []
    for svc, rs in by_svc.items():
        total = len(rs)
        if tag_key_filter:
            tagged = sum(1 for r in rs if any(t["Key"] == tag_key_filter for t in r.get("Tags",[])))
        else:
            tagged = sum(1 for r in rs if r.get("Tags"))
        untagged = total - tagged
        pct = tagged / total * 100 if total else 0
        stats.append({"service":svc,"total":total,"tagged":tagged,"untagged":untagged,"pct":pct})
    stats.sort(key=lambda x: x["total"], reverse=True)
    total_r = len(all_resources)
    total_t = sum(s["tagged"] for s in stats)
    total_u = sum(s["untagged"] for s in stats)
    overall = total_t / total_r * 100 if total_r else 0
    console.print(Panel(
        f"[bold]Total: {total_r} | Tagged: [green]{total_t}[/green] ({overall:.1f}%) | "
        f"Untagged: [red]{total_u}[/red] ({100-overall:.1f}%)[/bold]\n"
        f"Regions: {', '.join(chosen_regions)}"
        + (f"\nChecking key: [bold]{tag_key_filter}[/bold]" if tag_key_filter else ""),
        title="Overall Summary",
    ))
    t = Table(show_header=True, header_style="bold blue", title="Per-Service Breakdown")
    t.add_column("Service", width=22)
    t.add_column("Total", justify="right", width=8)
    t.add_column("Tagged", justify="right", width=8)
    t.add_column("Untagged", justify="right", width=10)
    t.add_column("% Tagged", justify="right", width=10)
    t.add_column("Status", width=18)
    for s in stats:
        if s["pct"] == 100:    status = "[green]✓ Complete[/green]"
        elif s["pct"] >= 80:   status = "[yellow]⚠ Mostly Tagged[/yellow]"
        elif s["pct"] >= 50:   status = "[yellow]⚠ Partial[/yellow]"
        elif s["pct"] > 0:     status = "[red]✗ Low Coverage[/red]"
        else:                   status = "[red]✗ Untagged[/red]"
        t.add_row(s["service"],str(s["total"]),str(s["tagged"]),str(s["untagged"]),f"{s['pct']:.1f}%",status)
    console.print(t)
    top_u = sorted([s for s in stats if s["untagged"]>0], key=lambda x:x["untagged"], reverse=True)[:10]
    if top_u:
        pt = Table(show_header=True, header_style="bold red", title="Top Untagged Services")
        pt.add_column("Priority", width=10)
        pt.add_column("Service", width=22)
        pt.add_column("Untagged", justify="right")
        for i,s in enumerate(top_u,1):
            pt.add_row(str(i),s["service"],str(s["untagged"]))
        console.print(pt)
    else:
        console.print("[success]All resources are tagged! ✓[/success]")
    _export_prompt(all_resources, default_name="tagging_status")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 9  – Linked Service Tagging (now graph-aware)
# ══════════════════════════════════════════════════════════════════════════════

def mode_linked_service_tagging() -> None:
    console.print(Panel(
        "[title]Mode 9 — Linked Service Tagging (Graph-Aware)[/title]\n"
        "Resolves the FULL dependency chain for any anchor service and tags\n"
        "every upstream/downstream service + their resources in one pass.\n"
        "Shared resources (consumed by multiple services) are tagged once."
    ))
    known_svcs = GRAPH.all_services()
    t = Table(show_header=True, header_style="bold blue", title="Graph-aware Anchor Services")
    t.add_column("No", width=5)
    t.add_column("Service", width=20)
    t.add_column("Direct upstream deps", width=28)
    t.add_column("Direct downstream consumers", width=28)
    t.add_column("Label")
    for i, svc in enumerate(known_svcs, 1):
        m = GRAPH.meta(svc)
        ups = ", ".join(sorted(GRAPH.direct_deps(svc)))[:40] or "—"
        dns = ", ".join(sorted(GRAPH.direct_consumers(svc)))[:40] or "—"
        t.add_row(str(i), svc, ups, dns, m.get("label",""))
    console.print(t)

    sel = Prompt.ask("Select anchor service number").strip()
    try:
        anchor = known_svcs[int(sel) - 1]
    except (ValueError, IndexError):
        console.print("[error]Invalid selection.[/error]"); return

    chain_info = GRAPH.full_chain(anchor)
    upstream   = chain_info["upstream"]
    downstream = chain_info["downstream"]

    console.print(f"\n[info]Anchor: [bold]{anchor}[/bold][/info]")
    console.print(f"  Upstream (depends on):    {', '.join(sorted(upstream)) or 'none'}")
    console.print(f"  Downstream (consumed by): {', '.join(sorted(downstream)) or 'none'}")

    console.print("\n[bold]Which part of the chain do you want to tag?[/bold]")
    console.print("1. Anchor only")
    console.print("2. Anchor + upstream (dependencies)")
    console.print("3. Anchor + downstream (consumers)")
    console.print("4. Full chain (upstream + anchor + downstream)")
    scope = Prompt.ask("Scope", choices=["1","2","3","4"], default="4")

    services_to_tag: list[str] = [anchor]
    if scope in ("2","4"):
        services_to_tag.extend(sorted(upstream))
    if scope in ("3","4"):
        services_to_tag.extend(sorted(downstream))
    services_to_tag = list(dict.fromkeys(services_to_tag))  # preserve order, dedupe

    console.print(f"\n[info]Will scan {len(services_to_tag)} service(s): "
                  f"{', '.join(services_to_tag[:8])}{'…' if len(services_to_tag)>8 else ''}[/info]")

    # Show dependency tree
    if Confirm.ask("Show full dependency tree?", default=False):
        console.print(_render_dep_tree(anchor, GRAPH))

    regions = get_regions()
    chosen_regions = choose_from_list("Select region(s)", regions, allow_all=True)
    if not chosen_regions:
        console.print("[error]No regions selected.[/error]"); return

    tags = collect_tags()
    if not tags or not validate_tags_dict(tags):
        return

    dry_run = Confirm.ask("Dry run? (preview only)", default=False)

    for region in chosen_regions:
        console.print(f"\n[info]══ Region: {region} ══[/info]")
        try:
            all_linked = discover_chain_resources(services_to_tag, region)
            if not all_linked:
                console.print(f"[warn]No linked resources found in {region}.[/warn]"); continue

            # Summary by resource type
            by_type: dict[str, list] = {}
            for r in all_linked:
                rtype = r.get("ResourceType") or r.get("Service") or "unknown"
                by_type.setdefault(rtype, []).append(r)

            summary = Table(show_header=True, header_style="bold cyan",
                            title=f"Linked Resources in {region}")
            summary.add_column("Resource Type", width=22)
            summary.add_column("Count", justify="right", width=8)
            summary.add_column("Shared?", width=8)
            summary.add_column("Consumers", width=40)
            summary.add_column("Needs Update", justify="right", width=12)
            for rtype, rs in sorted(by_type.items()):
                needs = sum(1 for r in rs if _has_missing_tags(r, tags))
                consumers: set[str] = set()
                for r in rs:
                    consumers.update(r.get("ConsumedBy",[]))
                is_shared = "[shared]yes[/shared]" if len(consumers) > 1 else "no"
                summary.add_row(rtype, str(len(rs)), is_shared,
                                ", ".join(sorted(consumers))[:45], str(needs))
            console.print(summary)

            if Confirm.ask("Show all resource details?", default=False):
                show_resources_table(all_linked, proposed_tags=tags,
                                     title=f"All linked resources in {region}")

            arn_map = _build_arn_tag_map(all_linked, tags)
            if not arn_map:
                console.print(f"[success]{region}: all linked resources already compliant.[/success]"); continue
            if dry_run:
                console.print(f"[warn][DRY RUN] Would tag {len(arn_map)} linked resource(s) in {region}.[/warn]"); continue
            if Confirm.ask(f"Apply tags to all {len(arn_map)} linked resource(s) in {region}?"):
                tag_resources_by_arn(region, arn_map)
                console.print(f"[success]Linked tagging complete for {region}.[/success]")
        except Exception as exc:
            console.print(f"[error]Error in {region}: {exc}[/error]")
            _log("error","linked_tagging_failed", region=region, anchor=anchor, error=str(exc),
                 traceback=traceback.format_exc())
    console.print("[success]Linked service tagging complete.[/success]")


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 10 – Restore Removed Tags
# ══════════════════════════════════════════════════════════════════════════════

def mode_restore_tags() -> None:
    console.print(Panel(
        "[title]Mode 10 — Restore Removed Tags from Backup[/title]\n"
        "Replays a previously saved backup to re-apply tags to resources."
    ))
    backups = list_backups()
    if not backups:
        console.print(f"[warn]No backups found in {BACKUP_DIR}.[/warn]"); return
    t = Table(show_header=True, header_style="bold blue", title="Available Backups")
    t.add_column("No", width=5)
    t.add_column("File")
    t.add_column("Created (UTC)", width=22)
    t.add_column("Label", width=30)
    t.add_column("Resources", justify="right", width=10)
    for i, bp in enumerate(backups, 1):
        try:
            data = json.loads(bp.read_text())
            label = data.get("label","–")
            created = data.get("created_at","–")
            count = data.get("resource_count", len(data.get("resources",[])))
        except Exception:
            label, created, count = "–","–","?"
        t.add_row(str(i), bp.name, created, label, str(count))
    console.print(t)
    sel = Prompt.ask("Select backup number to restore").strip()
    try:
        chosen_backup = backups[int(sel) - 1]
    except (ValueError, IndexError):
        console.print("[error]Invalid selection.[/error]"); return
    backup_data = load_backup(chosen_backup)
    if not backup_data:
        return
    resources: list[dict] = backup_data.get("resources",[])
    if not resources:
        console.print("[warn]Backup is empty.[/warn]"); return
    console.print(f"\n[info]Backup: [bold]{chosen_backup.name}[/bold][/info]")
    console.print(f"[dim]Label: {backup_data.get('label')} | Created: {backup_data.get('created_at')} | Resources: {len(resources)}[/dim]\n")
    preview = Table(show_header=True, header_style="bold magenta", title="Tags to Restore", show_lines=True)
    preview.add_column("Service", width=14)
    preview.add_column("ARN")
    preview.add_column("Tags to Re-apply")
    for r in resources[:30]:
        tags_str = ", ".join(f"{t['Key']}={t.get('Value','')}" for t in r.get("Tags",[])) or "[dim]none[/dim]"
        preview.add_row(str(r.get("Service","-")), str(r.get("Arn","-")), tags_str)
    console.print(preview)
    if len(resources) > 30:
        console.print(f"[dim]… and {len(resources)-30} more[/dim]")
    dry_run = Confirm.ask("Dry run?", default=False)
    if not dry_run and not Confirm.ask(f"Re-apply tags to all {len(resources)} resource(s)?"):
        console.print("[warn]Aborted.[/warn]"); return
    by_region: dict[str, dict[str, dict]] = {}
    for r in resources:
        arn = r.get("Arn","")
        tags = {t["Key"]: t.get("Value","") for t in r.get("Tags",[])}
        if not tags:
            continue
        parts = arn.split(":")
        region = parts[3] if len(parts) > 3 else ""
        if not region:
            region = "us-east-1"
        by_region.setdefault(region, {})[arn] = tags
    if dry_run:
        total = sum(len(v) for v in by_region.values())
        console.print(f"[warn][DRY RUN] Would restore tags for {total} resource(s) across {len(by_region)} region(s).[/warn]")
        return
    for region, arn_tag_map in by_region.items():
        console.print(f"[info]Restoring {len(arn_tag_map)} resource(s) in {region}…[/info]")
        try:
            tag_resources_by_arn(region, arn_tag_map)
        except Exception as exc:
            console.print(f"[error]Restore failed in {region}: {exc}[/error]")
            _log("error","restore_failed", region=region, error=str(exc))
    console.print("[success]Tag restore complete.[/success]")
    _log("info","restore_complete", backup=str(chosen_backup), resources=len(resources))


# ══════════════════════════════════════════════════════════════════════════════
#  MODE 11 – Shared Resources Explorer  ★ NEW ★
# ══════════════════════════════════════════════════════════════════════════════

def mode_shared_resources_explorer() -> None:
    console.print(Panel(
        "[title]Mode 11 — Shared Resources Explorer[/title]\n"
        "Discovers resources that are consumed by multiple services.\n"
        "Shows full dependency trees, consumer cardinality heat-maps,\n"
        "tagging compliance across all consumers, and blast-radius analysis.",
        expand=False,
    ))

    console.print("\n[bold]Explorer options:[/bold]")
    console.print("1. Discover shared resources for a specific service chain")
    console.print("2. Show all graph-defined shared resource types")
    console.print("3. Critical service analysis (most-depended-on services)")
    console.print("4. Blast-radius analysis (impact if a service goes down)")
    console.print("5. Full graph overview")
    sub = Prompt.ask("Choice", choices=["1","2","3","4","5"])

    # ── Sub-mode 2: graph-defined shared resource types ──────────────────────
    if sub == "2":
        shared_map = GRAPH.shared_resource_types()
        if not shared_map:
            console.print("[warn]No shared resource types defined in graph.[/warn]"); return
        t = Table(show_header=True, header_style="bold blue",
                  title="Resource Types Shared Across Multiple Services", show_lines=True)
        t.add_column("Resource Type", width=28)
        t.add_column("Shared By (services)", width=50)
        t.add_column("Consumer Count", justify="right", width=15)
        t.add_column("Heat", width=10)
        for rt, svcs in sorted(shared_map.items(), key=lambda x: len(x[1]), reverse=True):
            count = len(svcs)
            if count >= 6:    heat = "[heat_hi]🔴 Critical[/heat_hi]"
            elif count >= 3:  heat = "[heat_md]🟡 High[/heat_md]"
            else:             heat = "[heat_lo]🟢 Moderate[/heat_lo]"
            t.add_row(rt, ", ".join(sorted(svcs)), str(count), heat)
        console.print(t)
        console.print(
            "\n[dim]Shared resource types are infrastructure primitives consumed by "
            "multiple services.\nTagging them consistently is critical for cost "
            "attribution, access control, and incident response.[/dim]"
        )
        return

    # ── Sub-mode 3: critical service ranking ─────────────────────────────────
    if sub == "3":
        console.print(Panel("[title]Critical Service Analysis — Ranked by Downstream Impact[/title]"))
        top = GRAPH.critical_services(top_n=20)
        t = Table(show_header=True, header_style="bold red",
                  title="Most Critical Services (most dependents = most risk)")
        t.add_column("Rank", width=6)
        t.add_column("Service", width=20)
        t.add_column("Label", width=35)
        t.add_column("Downstream count", justify="right", width=17)
        t.add_column("Direct consumers", width=40)
        t.add_column("Criticality", width=14)
        for rank, (svc, score) in enumerate(top, 1):
            m = GRAPH.meta(svc)
            if score >= 10:  crit = "[heat_hi]🔴 Critical[/heat_hi]"
            elif score >= 5: crit = "[heat_md]🟡 High[/heat_md]"
            elif score >= 2: crit = "[heat_lo]🟢 Medium[/heat_lo]"
            else:            crit = "[dim]Low[/dim]"
            direct = ", ".join(sorted(GRAPH.direct_consumers(svc)))[:45] or "—"
            t.add_row(str(rank), svc, m.get("label","")[:35], str(score), direct, crit)
        console.print(t)
        console.print(
            "\n[dim]Tip: Services ranked highest here should be tagged FIRST — "
            "untagged foundational services propagate attribution gaps to all consumers.[/dim]"
        )
        return

    # ── Sub-mode 4: blast-radius ──────────────────────────────────────────────
    if sub == "4":
        known_svcs = GRAPH.all_services()
        t = Table(show_header=True, header_style="bold blue")
        t.add_column("No", width=5)
        t.add_column("Service", width=20)
        t.add_column("Label")
        for i, svc in enumerate(known_svcs, 1):
            t.add_row(str(i), svc, GRAPH.meta(svc).get("label",""))
        console.print(t)
        sel = Prompt.ask("Select service number for blast-radius analysis").strip()
        try:
            target = known_svcs[int(sel) - 1]
        except (ValueError, IndexError):
            console.print("[error]Invalid selection.[/error]"); return
        blast = GRAPH.blast_radius(target)
        console.print(Panel(
            f"If [bold]{target}[/bold] became unavailable, [bold red]{len(blast)}[/bold red] "
            f"service(s) would be impacted.\n\n"
            f"Impacted: {', '.join(sorted(blast)) if blast else 'None'}",
            title=f"Blast Radius: {target}",
        ))
        # Show dependency tree
        console.print(_render_dep_tree(target, GRAPH))
        return

    # ── Sub-mode 5: full graph overview ───────────────────────────────────────
    if sub == "5":
        console.print(Panel("[title]Full Dependency Graph Overview[/title]"))
        known_svcs = GRAPH.all_services()
        t = Table(show_header=True, header_style="bold magenta",
                  title=f"Service Dependency Graph ({len(known_svcs)} services)", show_lines=True)
        t.add_column("Service", width=20)
        t.add_column("Label", width=35)
        t.add_column("Upstream (#)", justify="right", width=12)
        t.add_column("Downstream (#)", justify="right", width=14)
        t.add_column("Shared RTs", justify="right", width=11)
        t.add_column("Has Discovery?", width=14)
        for svc in known_svcs:
            m = GRAPH.meta(svc)
            up   = len(GRAPH.transitive_deps(svc))
            down = len(GRAPH.transitive_consumers(svc))
            sh   = len(m.get("shared_resource_types",[]))
            has_fn = "[green]yes[/green]" if m.get("discover_fn") else "[dim]no (generic)[/dim]"
            t.add_row(svc, m.get("label","")[:35], str(up), str(down), str(sh), has_fn)
        console.print(t)
        return

    # ── Sub-mode 1: discover shared resources for a chain ────────────────────
    console.print(Panel("[title]Shared Resource Discovery for a Service Chain[/title]"))
    known_svcs = GRAPH.all_services()
    t = Table(show_header=True, header_style="bold blue")
    t.add_column("No", width=5)
    t.add_column("Service", width=20)
    t.add_column("Label")
    for i, svc in enumerate(known_svcs, 1):
        t.add_row(str(i), svc, GRAPH.meta(svc).get("label",""))
    console.print(t)
    sel = Prompt.ask("Select anchor service number").strip()
    try:
        anchor = known_svcs[int(sel) - 1]
    except (ValueError, IndexError):
        console.print("[error]Invalid selection.[/error]"); return

    chain_info = GRAPH.full_chain(anchor)
    all_in_chain = sorted(chain_info["upstream"] | {anchor} | chain_info["downstream"])
    console.print(f"\n[info]Full chain for [bold]{anchor}[/bold]: {len(all_in_chain)} service(s)[/info]")

    # Show graph-defined shared resource types for this chain
    shared_types = GRAPH.shared_resource_types()
    chain_shared = {
        rt: [s for s in svcs if s in all_in_chain]
        for rt, svcs in shared_types.items()
        if any(s in all_in_chain for s in svcs)
    }
    if chain_shared:
        console.print(f"\n[shared]Graph predicts {len(chain_shared)} shared resource type(s) in this chain:[/shared]")
        for rt, svcs in sorted(chain_shared.items(), key=lambda x: len(x[1]), reverse=True):
            console.print(f"  [bold]{rt}[/bold] → shared by: {', '.join(svcs)}")

    # Ask whether to do a live scan
    if not Confirm.ask("\nRun live AWS scan to discover actual shared resources?", default=True):
        return

    regions = get_regions()
    chosen_regions = choose_from_list("Select region(s)", regions, allow_all=True)
    if not chosen_regions:
        console.print("[error]No regions selected.[/error]"); return

    # Filter chain to services with known discovery functions to avoid noisy generic scans
    scannable = [s for s in all_in_chain if GRAPH.meta(s).get("discover_fn")]
    if not scannable:
        console.print("[warn]No services in this chain have dedicated discovery functions. "
                      "Falling back to generic tag scan.[/warn]")
        scannable = all_in_chain

    console.print(f"\n[info]Scanning {len(scannable)} service(s) across {len(chosen_regions)} region(s)…[/info]")

    all_region_results: dict[str, list[dict]] = {}
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as prog:
        task = prog.add_task("Scanning…", total=len(chosen_regions))
        for region in chosen_regions:
            prog.update(task, description=f"Scanning {region}")
            try:
                resources = discover_chain_resources(scannable, region)
                for r in resources:
                    r["Region"] = region
                all_region_results[region] = resources
            except Exception as exc:
                console.print(f"[warn]Error scanning {region}: {exc}[/warn]")
            prog.advance(task)

    # Aggregate across regions, re-dedupe by ARN
    arn_all: dict[str, dict] = {}
    arn_consumers_all: dict[str, set[str]] = defaultdict(set)
    for region, resources in all_region_results.items():
        for r in resources:
            arn = r.get("Arn","")
            if not arn:
                continue
            if arn not in arn_all:
                arn_all[arn] = r
            for svc in r.get("ConsumedBy",[]):
                arn_consumers_all[arn].add(svc)

    # Identify ACTUALLY shared resources (2+ real consumers found)
    truly_shared = {
        arn: r for arn, r in arn_all.items()
        if len(arn_consumers_all[arn]) >= 2
    }

    if not truly_shared:
        console.print("[warn]No shared resources found across the scanned services.[/warn]")
        console.print("[dim]This may mean resources use dedicated (non-shared) instances, "
                      "or some services were not reachable.[/dim]")
    else:
        console.print(f"\n[shared]Found {len(truly_shared)} SHARED resource(s) across the chain:[/shared]\n")

        # Group by resource type
        by_type: dict[str, list[tuple[str,dict]]] = defaultdict(list)
        for arn, r in truly_shared.items():
            rtype = r.get("ResourceType") or r.get("Service") or "unknown"
            by_type[rtype].append((arn, r))

        for rtype, items in sorted(by_type.items(), key=lambda x: len(x[1]), reverse=True):
            console.print(f"\n[bold underline]{rtype}[/bold underline] ({len(items)} shared resource(s))")
            rt_table = Table(show_header=True, header_style="bold cyan", show_lines=True)
            rt_table.add_column("ARN", max_width=60, overflow="fold")
            rt_table.add_column("Region", width=14)
            rt_table.add_column("Consumed By", width=40)
            rt_table.add_column("Consumer Count", justify="right", width=15)
            rt_table.add_column("Tagged?", width=10)
            rt_table.add_column("Heat", width=10)
            for arn, r in sorted(items, key=lambda x: len(arn_consumers_all[x[0]]), reverse=True):
                consumers = sorted(arn_consumers_all[arn])
                count = len(consumers)
                if count >= 6:    heat = "[heat_hi]🔴 Critical[/heat_hi]"
                elif count >= 3:  heat = "[heat_md]🟡 High[/heat_md]"
                else:             heat = "[heat_lo]🟢 Moderate[/heat_lo]"
                is_tagged = "[green]yes[/green]" if r.get("Tags") else "[red]no[/red]"
                rt_table.add_row(
                    arn,
                    r.get("Region","-"),
                    ", ".join(consumers)[:45],
                    str(count),
                    is_tagged,
                    heat,
                )
            console.print(rt_table)

        # Tagging compliance for shared resources
        untagged_shared = [r for arn, r in truly_shared.items() if not r.get("Tags")]
        console.print(Panel(
            f"[bold]Shared Resource Summary[/bold]\n"
            f"  Total shared resources: [bold]{len(truly_shared)}[/bold]\n"
            f"  Tagged: [green]{len(truly_shared) - len(untagged_shared)}[/green]\n"
            f"  Untagged: [red]{len(untagged_shared)}[/red]\n\n"
            "[dim]Untagged shared resources are a critical cost-attribution and "
            "security-compliance risk because costs and access span multiple services.[/dim]",
            title="Compliance Summary",
        ))

        if untagged_shared and Confirm.ask(f"\nTag all {len(untagged_shared)} untagged shared resource(s) now?"):
            shared_tags = collect_tags(prompt_prefix="Tags to apply to shared resources: ")
            if shared_tags and validate_tags_dict(shared_tags):
                by_region: dict[str, list[dict]] = defaultdict(list)
                for r in untagged_shared:
                    by_region[r.get("Region","us-east-1")].append(r)
                for region, rs in by_region.items():
                    arn_map = _build_arn_tag_map(rs, shared_tags)
                    if arn_map:
                        tag_resources_by_arn(region, arn_map)
                console.print("[success]Shared resources tagged.[/success]")

    # Export
    all_flat = [
        {**r, "ConsumedBy": sorted(arn_consumers_all.get(r.get("Arn",""), set()))}
        for r in arn_all.values()
    ]
    _export_prompt(all_flat, default_name=f"shared_resources_{anchor}")


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

MENU = {
    "1":  ("Automatic Tagging — All services, all regions",           mode_auto_all_regions_all_services),
    "2":  ("Create SCP + Tag Policy",                                  mode_create_scp_tag_policy),
    "3":  ("Manual Interactive Tagging",                               mode_manual_tagging),
    "4":  ("Automatic Tagging — Region-wise selection",                mode_auto_regionwise),
    "5":  ("List Tagged Resources",                                    mode_list_tagged_resources),
    "6":  ("Untag Resources  [creates mandatory backup]",              mode_untag_resources),
    "7":  ("Show All Services (reminder)",                             show_all_services),
    "8":  ("Tagging Status Overview (analytics dashboard)",            mode_show_tagging_status),
    "9":  ("Linked Service Tagging  [graph-aware, full chain]",        mode_linked_service_tagging),
    "10": ("Restore Removed Tags from Backup",                         mode_restore_tags),
    "11": ("Shared Resources Explorer  [cross-service dependency map]",mode_shared_resources_explorer),
}


def main() -> None:
    console.print(Panel(
        "[title]AWS Tag Manager — Production Edition v3.0[/title]\n"
        "[dim]Dynamic dependency graph · Shared-resource explorer · "
        f"Blast-radius analysis\nLogs → {_log_file}\nBackups → {BACKUP_DIR}[/dim]",
        expand=False,
    ))
    for key, (label, _) in MENU.items():
        star = " ★" if key == "11" else ""
        console.print(f"  [bold cyan]{key:>2}.[/bold cyan] {label}{star}")

    choice = Prompt.ask("\nEnter choice", choices=list(MENU.keys()))
    _, fn = MENU[choice]
    try:
        fn()
    except KeyboardInterrupt:
        console.print("\n[warn]Interrupted by user.[/warn]")
        sys.exit(0)
    except Exception as exc:
        console.print(f"\n[error]Unexpected error: {exc}[/error]")
        _log("error","unhandled_exception", error=str(exc), traceback=traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[warn]Interrupted.[/warn]")
        sys.exit(0)
