# OrderPulse — End-to-End DevSecOps & Hybrid-to-AWS Cloud Migration

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-1.31%20(K3s%20%26%20EKS)-326CE5.svg)](https://kubernetes.io/)
[![Terraform](https://img.shields.io/badge/Terraform-IaC-7B42BC.svg)](https://www.terraform.io/)
[![AWS](https://img.shields.io/badge/AWS-EKS%20%7C%20RDS%20%7C%20VPC-FF9900.svg)](https://aws.amazon.com/)

**OrderPulse** is a stateful, cloud-native Order & Inventory Processing platform built to demonstrate real-world **DevSecOps automation**, **high-concurrency distributed systems patterns**, and a **zero-exposure database & workload migration** from an on-premises Kubernetes cluster to **Amazon EKS & Amazon RDS (PostgreSQL 16)**.

---

## Architecture Overview

### Phase 1: Hybrid On-Premises Lab (Two-Mac Distributed Topology)
To eliminate resource contention on 8GB edge hardware, control-plane tooling and production workloads were decoupled across two machines over LAN:
* **MacBook Neo (Control Plane & CI/CD Server):** Hosts Jenkins Controller, Git, Docker Buildx, `kubectl`, `helm`, and `terraform`.
* **Mac Mini M2 (Bare-Metal "On-Prem" K8s Node):** Dedicated headless server running Colima + K3s (`onprem-cluster`), hosting PostgreSQL 16 (StatefulSet + PVC), Redis 7, microservices, and Prometheus/Grafana.

### Phase 2: AWS Cloud Production Architecture (`ap-southeast-2` Sydney)
```text
                        [ Internet / Load Test Clients ]
                                       │
                                       ▼
                     ┌───────────────────────────────────┐
                     │   AWS Elastic Load Balancer (ELB) │
                     │        (Public Subnets AZ a/b)    │
                     └─────────────────┬─────────────────┘
                                       │
         ┌─────────────────────────────┴─────────────────────────────┐
         ▼                                                           ▼
┌─────────────────────────────────────────┐ ┌─────────────────────────────────────────┐
│     EKS Worker Node (t4g.medium ARM64)  │ │     EKS Worker Node (t4g.medium ARM64)  │
│  ┌─────────────┐   ┌─────────────────┐  │ │  ┌─────────────┐   ┌─────────────────┐  │
│  │  order-api  │   │inventory-worker │  │ │  │  order-api  │   │inventory-worker │  │
│  └──────┬──────┘   └────────┬────────┘  │ │  └──────┬──────┘   └────────┬────────┘  │
└─────────┼───────────────────┼───────────┘ └─────────┼───────────────────┼───────────┘
          │                   │                       │
          ▼                   ▼                       ▼
   ┌─────────────────────────────────────────────────────┐
   │      Redis 7 (Cache-Aside & Async Order Queue)      │
   └──────────────────────────┬──────────────────────────┘
                              │ (Private Subnets — Zero Public Access)
                              ▼
   ┌─────────────────────────────────────────────────────┐
   │      Amazon RDS PostgreSQL 16 (db.t4g.micro)        │
   │   Pessimistic Row Locking (SELECT ... FOR UPDATE)   │
   └─────────────────────────────────────────────────────┘


```

---

## Live Cloud Migration & Observability Proof

### 1. Amazon EKS Cluster & Graviton Worker Nodes (`ap-southeast-2`)
![Amazon EKS Cluster](docs/images/eks-cluster.png)

![EKS Control Plane & Pods CLI](docs/images/eks-cli-proof.png)

### 2. Private Amazon RDS PostgreSQL 16 & Multi-AZ Load Balancer
![Amazon RDS PostgreSQL](docs/images/rds-postgres.png)

![AWS Load Balancer Targets](docs/images/ec2-elb.png)

### 3. Live Grafana SRE & Business Metrics on AWS EKS
![Grafana Dashboard](docs/images/grafana-dashboard.png)
