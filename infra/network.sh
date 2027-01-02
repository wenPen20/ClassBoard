#!/usr/bin/env bash
# Creates the ClassBoard VPC, two public subnets across two AZs, internet gateway,
# public route table with S3 and DynamoDB Gateway Endpoints, and alb-sg / app-sg.
# Run in AWS CloudShell or a terminal authenticated to us-east-1.

set -euo pipefail

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
TAG_PROJECT="Key=Project,Value=ClassBoard"

# AWS allows two networks with the same name, and the other scripts would not know which to use.
EXISTING=$(aws ec2 describe-vpcs --region "$REGION" \
  --filters "Name=tag:Name,Values=classboard-vpc" --query 'length(Vpcs)' --output text)
if [ "$EXISTING" != "0" ]; then
  echo "Stopped: classboard-vpc already exists in ${REGION}. Delete it first to start again." >&2
  exit 1
fi

echo "Creating VPC classboard-vpc (10.0.0.0/16) in ${REGION}..."
VPC_ID=$(aws ec2 create-vpc \
  --region "$REGION" \
  --cidr-block 10.0.0.0/16 \
  --tag-specifications "ResourceType=vpc,Tags=[{Key=Name,Value=classboard-vpc},{${TAG_PROJECT}}]" \
  --query 'Vpc.VpcId' --output text)

aws ec2 modify-vpc-attribute --region "$REGION" --vpc-id "$VPC_ID" --enable-dns-support '{"Value":true}'
aws ec2 modify-vpc-attribute --region "$REGION" --vpc-id "$VPC_ID" --enable-dns-hostnames '{"Value":true}'

echo "Creating and attaching Internet Gateway..."
IGW_ID=$(aws ec2 create-internet-gateway \
  --region "$REGION" \
  --tag-specifications "ResourceType=internet-gateway,Tags=[{Key=Name,Value=classboard-igw},{${TAG_PROJECT}}]" \
  --query 'InternetGateway.InternetGatewayId' --output text)

aws ec2 attach-internet-gateway --region "$REGION" --vpc-id "$VPC_ID" --internet-gateway-id "$IGW_ID"

echo "Creating public subnets in ${REGION}a and ${REGION}b..."
SUBNET_A=$(aws ec2 create-subnet \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --cidr-block 10.0.1.0/24 \
  --availability-zone "${REGION}a" \
  --tag-specifications "ResourceType=subnet,Tags=[{Key=Name,Value=classboard-subnet-public1-${REGION}a},{${TAG_PROJECT}}]" \
  --query 'Subnet.SubnetId' --output text)

SUBNET_B=$(aws ec2 create-subnet \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --cidr-block 10.0.2.0/24 \
  --availability-zone "${REGION}b" \
  --tag-specifications "ResourceType=subnet,Tags=[{Key=Name,Value=classboard-subnet-public2-${REGION}b},{${TAG_PROJECT}}]" \
  --query 'Subnet.SubnetId' --output text)

# Auto-assign public IPv4 so instances can pull from GitHub and reach SSM without a NAT gateway
aws ec2 modify-subnet-attribute --region "$REGION" --subnet-id "$SUBNET_A" --map-public-ip-on-launch
aws ec2 modify-subnet-attribute --region "$REGION" --subnet-id "$SUBNET_B" --map-public-ip-on-launch

echo "Creating public route table and default internet route..."
RTB_ID=$(aws ec2 create-route-table \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=route-table,Tags=[{Key=Name,Value=classboard-rtb-public},{${TAG_PROJECT}}]" \
  --query 'RouteTable.RouteTableId' --output text)

aws ec2 create-route --region "$REGION" --route-table-id "$RTB_ID" --destination-cidr-block 0.0.0.0/0 --gateway-id "$IGW_ID" >/dev/null
aws ec2 associate-route-table --region "$REGION" --route-table-id "$RTB_ID" --subnet-id "$SUBNET_A" >/dev/null
aws ec2 associate-route-table --region "$REGION" --route-table-id "$RTB_ID" --subnet-id "$SUBNET_B" >/dev/null

echo "Creating free Gateway Endpoints for S3 and DynamoDB on ${RTB_ID}..."
S3_VPCE=$(aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --vpc-endpoint-type Gateway \
  --service-name "com.amazonaws.${REGION}.s3" \
  --route-table-ids "$RTB_ID" \
  --tag-specifications "ResourceType=vpc-endpoint,Tags=[{Key=Name,Value=classboard-vpce-s3},{${TAG_PROJECT}}]" \
  --query 'VpcEndpoint.VpcEndpointId' --output text)

DDB_VPCE=$(aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --vpc-endpoint-type Gateway \
  --service-name "com.amazonaws.${REGION}.dynamodb" \
  --route-table-ids "$RTB_ID" \
  --tag-specifications "ResourceType=vpc-endpoint,Tags=[{Key=Name,Value=classboard-ddb-endpoint},{${TAG_PROJECT}}]" \
  --query 'VpcEndpoint.VpcEndpointId' --output text)

echo "Creating security groups alb-sg and app-sg..."
ALB_SG=$(aws ec2 create-security-group \
  --region "$REGION" \
  --group-name alb-sg \
  --description "ClassBoard ALB security group" \
  --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[{${TAG_PROJECT}}]" \
  --query 'GroupId' --output text)

APP_SG=$(aws ec2 create-security-group \
  --region "$REGION" \
  --group-name app-sg \
  --description "ClassBoard EC2 app security group" \
  --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[{${TAG_PROJECT}}]" \
  --query 'GroupId' --output text)

# Remove default allow-all outbound rule from both groups before adding tight rules
aws ec2 revoke-security-group-egress --region "$REGION" --group-id "$ALB_SG" --protocol -1 --cidr 0.0.0.0/0
aws ec2 revoke-security-group-egress --region "$REGION" --group-id "$APP_SG" --protocol -1 --cidr 0.0.0.0/0

# alb-sg: HTTP 80 from internet, TCP 8000 outbound to app-sg only
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$ALB_SG" --protocol tcp --port 80 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-egress --region "$REGION" --group-id "$ALB_SG" \
  --ip-permissions "[{\"IpProtocol\":\"tcp\",\"FromPort\":8000,\"ToPort\":8000,\"UserIdGroupPairs\":[{\"GroupId\":\"${APP_SG}\"}]}]"

# app-sg: TCP 8000 from alb-sg only, HTTPS 443 outbound (AWS SGs do not block VPC DNS on 10.0.0.2)
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$APP_SG" --protocol tcp --port 8000 --source-group "$ALB_SG"
aws ec2 authorize-security-group-egress --region "$REGION" --group-id "$APP_SG" --protocol tcp --port 443 --cidr 0.0.0.0/0

echo ""
echo "Network setup complete:"
echo "  VPC_ID=$VPC_ID"
echo "  IGW_ID=$IGW_ID"
echo "  SUBNET_A=$SUBNET_A"
echo "  SUBNET_B=$SUBNET_B"
echo "  RTB_ID=$RTB_ID"
echo "  S3_VPCE=$S3_VPCE"
echo "  DDB_VPCE=$DDB_VPCE"
echo "  ALB_SG=$ALB_SG"
echo "  APP_SG=$APP_SG"
