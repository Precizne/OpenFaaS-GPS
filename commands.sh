#!/usr/bin/env bash
# ============================================================================
#   GPS Microservice on OpenFaaS - Complete Commands Guide
#   Course: CSS421 - Edge Computing | IIIT Kottayam
# ============================================================================
# Run each section sequentially. Read comments before executing.
# Tested on: Minikube v1.32+ | Helm v3.14+ | faas-cli 0.16+
# ============================================================================


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 1: START MINIKUBE CLUSTER                                         ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Start minikube with enough resources for OpenFaaS
minikube start --cpus=2 --memory=4096 --driver=docker

# Verify the cluster is running
minikube status
kubectl cluster-info
kubectl get nodes


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 2: CREATE NAMESPACES FOR OPENFAAS                                 ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# OpenFaaS requires two namespaces:
#   openfaas    → core components (gateway, controller, nats, prometheus)
#   openfaas-fn → deployed functions run here
kubectl apply -f https://raw.githubusercontent.com/openfaas/faas-netes/master/namespaces.yml

# Verify namespaces were created
kubectl get namespaces


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 3: INSTALL OPENFAAS VIA HELM CHART                                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Add the OpenFaaS Helm repository
helm repo add openfaas https://openfaas.github.io/faas-netes/
helm repo update

# Install OpenFaaS Community Edition
# Key configuration:
#   - functionNamespace: where your functions will be deployed
#   - generateBasicAuth: auto-generate admin password
#   - gateway.replicas: number of gateway pods
helm install openfaas openfaas/openfaas \
    --namespace openfaas \
    --set functionNamespace=openfaas-fn \
    --set generateBasicAuth=true \
    --set gateway.replicas=1 \
    --set queueWorker.replicas=1 \
    --set operator.create=false \
    --set faasnetes.imagePullPolicy=IfNotPresent \
    --set basicAuthPlugin.replicas=1

# Wait for all OpenFaaS pods to be Ready (this may take 1-2 minutes)
kubectl rollout status -n openfaas deploy/gateway --timeout=120s

# Verify all pods are running
kubectl get pods -n openfaas


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 4: ACCESS THE OPENFAAS GATEWAY                                    ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Retrieve the auto-generated admin password
PASSWORD=$(kubectl get secret -n openfaas basic-auth -o jsonpath="{.data.basic-auth-password}" | base64 --decode)
echo "OpenFaaS Admin Password: $PASSWORD"

# Port-forward the gateway to localhost:8080  [run this in a SEPARATE terminal]
kubectl port-forward -n openfaas svc/gateway 8080:8080 &

# Wait a moment for port-forward to establish
sleep 3

# Login to OpenFaaS CLI
echo -n "$PASSWORD" | faas-cli login --username admin --password-stdin --gateway http://127.0.0.1:8080

# Verify connection - list deployed functions (should be empty)
faas-cli list --gateway http://127.0.0.1:8080


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 5: INSTALL FAAS-CLI (if not already installed)                    ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Install faas-cli
curl -sL https://cli.openfaas.com | sudo sh

# Verify installation
faas-cli version


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 6: PULL FUNCTION TEMPLATES                                        ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Navigate to your project directory
# cd /path/to/project/dir

# Pull the python3-http template from the OpenFaaS template store
faas-cli template store pull python3-http

# Verify templates are available
faas-cli template store list | grep python3


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 7: LOGIN TO DOCKER HUB                                            ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# OpenFaaS CE requires public images - login to Docker Hub first
docker login
# Enter your Docker Hub username (precizne) and password/token when prompted


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 8: BUILD, PUSH & DEPLOY FUNCTIONS                                 ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# faas-cli up = build + push + deploy in one command
# Images will be pushed to Docker Hub as precizne/gps-locator and precizne/gps-dashboard
faas-cli up -f stack.yml --gateway http://127.0.0.1:8080

# Verify functions are deployed and ready
faas-cli list --gateway http://127.0.0.1:8080

# Check function pods are running
kubectl get pods -n openfaas-fn

# Wait for pods to be ready (should be quick)
kubectl rollout status -n openfaas-fn deploy/gps-locator --timeout=60s
kubectl rollout status -n openfaas-fn deploy/gps-dashboard --timeout=60s


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 9: TEST THE GPS-LOCATOR FUNCTION                                  ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Test 1: Invoke via faas-cli (auto-detect IP → falls back to demo IP)
echo "" | faas-cli invoke gps-locator --gateway http://127.0.0.1:8080

# Test 2: Invoke via curl - GET request
curl -s http://127.0.0.1:8080/function/gps-locator | python3 -m json.tool

# Test 3: Invoke with a specific IP (Google DNS - Mountain View, CA)
curl -s -X POST http://127.0.0.1:8080/function/gps-locator \
    -H "Content-Type: application/json" \
    -d '{"ip": "8.8.8.8"}' | python3 -m json.tool

# Test 4: Invoke with a query parameter
curl -s "http://127.0.0.1:8080/function/gps-locator?ip=1.1.1.1" | python3 -m json.tool

# Test 5: Invoke with an Indian IP for local demonstration
curl -s -X POST http://127.0.0.1:8080/function/gps-locator \
    -H "Content-Type: application/json" \
    -d '{"ip": "49.37.153.10"}' | python3 -m json.tool


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 10: TEST THE GPS-DASHBOARD                                        ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Open the dashboard in your default browser
xdg-open http://127.0.0.1:8080/function/gps-dashboard

# Or open manually in browser:
echo "Dashboard URL: http://127.0.0.1:8080/function/gps-dashboard"


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 11: VIEW OPENFAAS PORTAL UI                                       ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# The OpenFaaS UI portal is accessible at:
echo "OpenFaaS Portal: http://127.0.0.1:8080/ui/"
# Login with username: admin and the password from Phase 4


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 12: USEFUL DEBUGGING COMMANDS                                     ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# View function logs
faas-cli logs gps-locator --gateway http://127.0.0.1:8080
faas-cli logs gps-dashboard --gateway http://127.0.0.1:8080

# View pod logs directly
kubectl logs -n openfaas-fn deploy/gps-locator
kubectl logs -n openfaas-fn deploy/gps-dashboard

# Describe a function pod (for troubleshooting)
kubectl describe pod -n openfaas-fn -l faas_function=gps-locator

# Check OpenFaaS gateway logs
kubectl logs -n openfaas deploy/gateway -c gateway

# List all resources in both namespaces
kubectl get all -n openfaas
kubectl get all -n openfaas-fn


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  PHASE 13: CLEANUP (when done)                                           ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Remove deployed functions
faas-cli remove -f stack.yml --gateway http://127.0.0.1:8080

# Uninstall OpenFaaS
helm uninstall openfaas -n openfaas

# Delete namespaces
kubectl delete namespace openfaas
kubectl delete namespace openfaas-fn

# Stop minikube
minikube stop

# (Optional) Delete the entire minikube cluster
# minikube delete
