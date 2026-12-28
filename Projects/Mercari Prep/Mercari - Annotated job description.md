---
tags: [mercari, job-description, keywords]
source: "[[Mercari Security Engineer Internship JD]]"
domain: mobile-security
date: 2026-12-28
para: Projects
project: Mercari Prep
---
# Mercari job description keywords — Security Engineer Intern

> [!info] How to annotate
> For each keyword, fill in both lines:
> - **My experience**: a concrete example (project, Enedis, school). Leave it empty if you have none.
> - **To work on**: what you are missing, and the link to the study note.
>
> Then add a tag: `#strong` (I can talk about it for 5 minutes), `#medium` (I know the basics) or `#weak` (review first).
> The link after the arrow points to the matching roadmap note.

> [!warning] Items marked (confirm)
> They are guesses from what I know of your projects. Keep them only if they are true, and fill in the detail. In the interview, every line here can turn into a follow-up question.

## 1. Internship responsibilities
*Topics listed under "The role" and "Work Responsibilities".*

- **Monitoring and log analysis** → [[Security log sources]] #weak
  - My experience: Custom Prometheus exporter for tiny-cni (tiny-agent) with its Grafana dashboard; full Grafana dashboard for pomopensource with business stats (5k users). A bit of Kubernetes log analysis during CKA prep. These are mostly metrics, not logs.
  - To work on: real log analysis: Kubernetes audit logs on the homelab, GCP Cloud Audit Logs, writing queries that spot anomalies. → [[Security log sources]] · [[Kubernetes Audit Logs]]
- **Threat modeling** → [[Threat Modeling]] #medium
  - My experience: STRIDE threat model of the iOS peer-to-peer communication app (group project), with the Microsoft method: data flow diagram, trust boundaries, STRIDE per element, mitigations. Example threat and mitigation: (confirm: add one).
  - To work on: be able to run a threat model live on any system (practice on the homelab and on a CI/CD pipeline to GKE), not only recite the steps. → [[Threat Modeling]] · [[STRIDE]] · [[Security Design - Exercises]]
- **Security review / security design** → [[Security Design - Exercises]] #medium
  - My experience: Threat model and OWASP MASVS audit of the iOS app.
  - To work on: answer open design questions out loud ("secure a CI/CD pipeline", "a pod is compromised, what now?"), with a diagram. → [[Security Design - Exercises]] · [[Defense in Depth]]
- **Code review** → [[Enedis - Checkmarx findings]] #medium
  - My experience: Reviewed and fixed Checkmarx findings in the Enedis codebase (see Vulnerability management). (confirm: pull request reviews for colleagues.)
  - To work on: spotting vulnerabilities by reading code without a scanner (injection, access control, path handling). → [[OWASP Top 10 2025]] · [[PortSwigger labs log]]
- **Security testing / penetration testing** → [[OWASP Top 10 2025]] #weak
  - My experience: Built the black-box environment used by the red team in the iOS project. No hands-on pentest yet.
  - To work on: PortSwigger Academy labs (SQLi, XSS, CSRF, path traversal, SSRF, access control), a few Root-Me / picoCTF web challenges, OWASP Juice Shop on the homelab. → [[PortSwigger labs log]]
- **Web and mobile application security testing** → [[Mobile Security - MASVS]] #medium
  - My experience: OWASP MASVS audit of an iOS peer-to-peer communication app (group project), where I was responsible for DevSecOps and governance: one verdict per MASVS control. (confirm: checklist review only, or actual tests following the MASTG.)
  - To work on: cite the MASVS categories (STORAGE, CRYPTO, AUTH, NETWORK, PLATFORM, CODE, RESILIENCE, PRIVACY) and my 2–3 main findings; web testing basics. → [[Mobile Security - MASVS]] · [[OWASP Top 10 2025]]
- **Security automation** → [[Security Automation]] #strong
  - My experience: Built several GitHub Actions pipelines with SAST, DAST, secret leak detection and dependency scanning (iOS project); Checkmarx in CI at Enedis; GitHub Actions CI/CD and GitOps (ArgoCD) on the homelab.
  - To work on: automation outside CI: scripts that query an API (GitHub, GCP, Kubernetes), compare the actual state with a policy and raise an alert; hardening the pipelines themselves (actions pinned by SHA, minimal `GITHUB_TOKEN` permissions). → [[Security Automation]] · [[GitHub Actions Security]]
- **Dashboards** → [[Security Dashboards]] #strong
  - My experience: Custom Prometheus exporter for tiny-cni and its Grafana dashboard; full pomopensource Grafana dashboard with business stats (5k users).
  - To work on: security-focused dashboards: findings trend, ATT&CK coverage, time to remediate, alert volume. → [[Security Dashboards]]
- **Compliance checks** → [[Security Automation]] #medium
  - My experience: OWASP MASVS audit of the iOS app: checking the app against a standard, with a verdict per control.
  - To work on: automated compliance checks against a benchmark: run `kube-bench` (CIS) on the homelab and fix 2–3 findings; check GitHub settings (branch protection) with a script. → [[Security Automation]] · [[Kubernetes Goat log]]
- **Asset inventory reconciliation** → [[Security Automation]] #medium
  - My experience: -
  - To work on:  -
- **Alerting / detection rules tuning** → [[Alert Tuning]] #weak
  - My experience: -
  - To work on: false positives and negatives, alert fatigue, thresholds and exclusions; add one security alert to the homelab Grafana. → [[Alert Tuning]] · [[Detection log]]
- **Anomaly detection in logs** → [[Detection log]] #weak
  - My experience: None.
  - To work on: write 2 Sigma rules (login brute force, ClusterRoleBinding to `cluster-admin`) and a SQL query that spots an anomaly in a log table. → [[Detection log]] · [[Sigma Rules]]
- **Misconfigurations / policy violations** → [[OPA Gatekeeper and Kyverno]] #weak
  - My experience: (confirm: Trivy also scanning configuration files such as Dockerfiles or manifests, not only dependencies.)
  - To work on: Pod Security Standards, Kyverno or Gatekeeper policies on the homelab, `kube-bench`. → [[OPA Gatekeeper and Kyverno]] · [[Pod Security Standards]]
- **Vulnerability management / triage / remediation** → [[Vulnerability Management]] #strong
  - My experience: At Enedis, ran Checkmarx (SAST) in CI and brought findings from ~4,000 down to 25: triaged false positives, grouped findings by type, fixed root causes (path traversal, XSS, SQL injection), and kept new vulnerabilities from coming back through the CI. (confirm: how the 4,000 were actually reduced, and what the CI enforces.) Details in [[Enedis - Checkmarx findings]].
  - To work on: prioritizing beyond the scanner's severity (CVSS, EPSS, CISA KEV, asset exposure); telling the story in STAR format with 2 concrete examples. → [[Vulnerability Management]] · [[CVSS and EPSS]]
- **Security research (AI system security, supply chain risks)** → [[OWASP Top 10 LLM]] · [[SLSA]] #weak
  - My experience: No security research yet. Technical deep dives written up: blog article on how ClusterIP Services work through kube-proxy iptables rules; ADRs for tiny-cni.
  - To work on: one short write-up on a security topic (e.g. supply chain signing with cosign, or a Falco bypass), possibly as a blog post. → [[OWASP Top 10 LLM]] · [[SLSA]] · [[Sigstore and cosign]]
- **Documentation (secure development guidelines, security playbooks, onboarding material)** → [[Incident Response]] #strong
  - My experience: Documentation for the iOS project: OWASP MASVS audit, threat model, SBOM. Onboarding documentation for the Enedis lab. ADRs for tiny-cni. Technical blog.
  - To work on: know what a security playbook (runbook) contains: trigger, steps, owners, communication. → [[Incident Response]]
- **Technical project management** #medium
  - My experience: Lead role on Condensation, an EPITA project in a team of 4: full-stack app (Kafka, Java modulith, Bun/Next.js frontend) deployed on a single-node Kubernetes cluster on my VPS; I owned the infrastructure and the authentication service. At Enedis, responsible for the architecture on application refactors.
  - To work on: be ready to explain how I split the work, planned, and handled a disagreement or a delay. → [[STAR stories]]

## 2. Team technical areas
*Listed under "About Our Teams".*

### Threat Detection and Response
- **Security logging** → [[GCP Cloud Audit Logs]] #weak
  - My experience: None in a security context.
  - To work on: what to log (who, what, when, from where, result) and what never to log; GCP, Kubernetes and GitHub audit logs. → [[Security log sources]] · [[GCP Cloud Audit Logs]]
- **Detection engineering / detection-as-code** → [[Detection as Code]] #weak
  - My experience: No detection experience, but used to the same workflow through GitOps and CI (versioned config, review, automated deployment).
  - To work on: Sigma format, mapping rules to MITRE ATT&CK, testing rules in CI. → [[Detection as Code]] · [[Sigma Rules]]
- **SOAR automation** → [[SOAR]] #weak
  - My experience: None.
  - To work on: what a SOAR does (enrichment, automated first actions) and where AI fits in. → [[SOAR]]
- **Incident response / investigations** → [[Incident Response]] #weak
  - My experience: (confirm: a production outage handled at Enedis or on pomopensource; not a security incident, but the same process: detect, contain, fix, post-mortem.)
  - To work on: the incident response phases and one example told in STAR format. → [[Incident Response]]
- **AI-assisted workflows** → [[AI for Security Operations]] #medium
  - My experience: llm-assisted-vault, a Claude API pipeline that auto-files my Obsidian notes; fine-tuning a model that turns natural-language Kubernetes requests into kubectl commands; itadaki, an EPITA Spring AI project (meal-photo calorie app).
  - To work on: apply it to security: alert triage, incident summaries, and the risks (prompt injection, sensitive data sent to a third party). → [[AI for Security Operations]] · [[Prompt Injection]]

### Platform Security
- **Access management (GitHub, GCP, PAM)** → [[GCP IAM]] · [[GitHub Actions Security]] #medium
  - My experience: Secrets in GitHub Actions and Sealed Secrets on the homelab; authentication service of Condensation. (confirm: AWS access management at Enedis.)
  - To work on: GCP IAM (hierarchy, roles, service accounts, impersonation), the AWS → GCP mapping, what PAM means (privileged access management, just-in-time access). → [[GCP IAM]] · [[AWS vs GCP IAM]]
- **CI/CD security** → [[OWASP Top 10 CI-CD Risks]] #strong
  - My experience: GitHub Actions pipelines with SAST, DAST, secret detection and dependency scanning (iOS project); Checkmarx in CI at Enedis.
  - To work on: securing the pipeline itself: OIDC instead of long-lived secrets (GitHub Actions → cloud), `pull_request_target` risks, pinning actions by SHA, minimal permissions; Mercari's Token Server article. → [[OWASP Top 10 CI-CD Risks]] · [[CI-CD Secrets and OIDC]] · [[Mercari - Token Server]]
- **Infrastructure-as-code security** → [[Terraform Security]] #medium
  - My experience: GitOps with ArgoCD on the homelab (App of Apps, sync-waves), Helm charts, Ansible at Enedis.
  - To work on: Terraform (no experience yet): state containing secrets, policy as code (Checkov, Trivy, OPA/Conftest), plan reviews. → [[Terraform Security]]
- **Supply chain risk management** → [[SLSA]] · [[Sigstore and cosign]] · [[SBOM]] #medium
  - My experience: SBOM documentation for the iOS project; dependency scanning with Trivy and GitHub code scanning.
  - To work on: artifact signing (cosign), SLSA levels and provenance, verification at deploy time (Binary Authorization). → [[SLSA]] · [[Sigstore and cosign]] · [[Binary Authorization]]
- **Kubernetes security** → [[Kubernetes Threat Matrix]] · [[Kubernetes RBAC]] #medium
  - My experience: tiny-cni, my own CNI plugin in Go (network namespaces, veth pairs, bridge, iptables, own IPAM); k3s homelab with Sealed Secrets, cert-manager and Envoy Gateway; CKA preparation.
  - To work on: RBAC and dangerous verbs, Pod Security Standards, NetworkPolicy, container escapes, the threat matrix. Check which CNI the homelab runs: Flannel does not enforce NetworkPolicy. → [[Kubernetes Threat Matrix]] · [[Kubernetes RBAC]] · [[NetworkPolicy]] · [[Container Escapes]]
- **Guardrails / secure SDLC** → [[Admission Controllers]] #medium
  - My experience: In the iOS project, security built into the lifecycle: threat model at design time, MASVS audit, security scans on every push. (confirm: whether the CI blocks merges on findings.)
  - To work on: guardrails in Kubernetes (admission control, Kyverno/Gatekeeper) and in GCP (Organization Policies). → [[Admission Controllers]] · [[GCP Org Policies and VPC-SC]]

## 3. Required skills
*"Required Experience/Skills": each one needs at least one example.*

- **Interest in cybersecurity and engineering** #strong
  - My experience: Homelab built progressively (k3s, GitOps, observability), tiny-cni, technical blog, DevSecOps role on the iOS project, Checkmarx remediation at Enedis.
  - To work on: a clear 1-minute answer to "why security?". → [[Personal pitch EN]]
- **Programming: Go, Python, PHP, JavaScript** → [[LeetCode - Patterns]] #strong
  - My experience: Go (tiny-cni, LeetCode practice); JavaScript/TypeScript (Next.js, React); Java (Condensation backend, Spring AI); Kotlin (Android project); some Python (an older portfolio optimizer project).
  - To work on: Python for security scripts (log parsing, API calls), since it is the most common language in security teams. → [[Security scripts]]
- **Linux: common commands and scripting** → [[Linux Capabilities]] #strong
  - My experience: k3s cluster on OVH VPS, Ubuntu on a NAS, network work by hand with `ip` and `iptables` for tiny-cni, Ansible at Enedis.
  - To work on: Linux security mechanisms: capabilities, seccomp, AppArmor/SELinux. → [[Linux Capabilities]] · [[seccomp]]
- **SQL and data querying** → [[SQL - Refresher]] #medium
  - My experience: MySQL databases on the homelab; SQL questions in the Mercari HackerRank test. (confirm: SQL in full-stack work at Enedis.)
  - To work on: `GROUP BY` / `HAVING`, window functions, date filters; querying logs with SQL. → [[SQL - Refresher]]
- **Interpersonal and communication skills** → [[STAR stories]] #strong
  - My experience: Ran technical interviews of candidates at Enedis (the two candidates my team validated were hired); presented the itadaki project; technical blog; team projects at EPITA.
  - To work on: 4–5 STAR stories ready. → [[STAR stories]]
- **English: CEFR B2** → [[Personal pitch EN]] #medium
  - My experience: Algebra International Summer School (courses and exam in English). (confirm: TOEIC score.)
  - To work on: speak fluently about my projects out loud; mock interviews in English. → [[Personal pitch EN]] · [[Mock interviews - Feedback]]

## 4. Preferred skills
*"Preferred Experience/Skills": what sets you apart.*

- **Security conferences (SECCON, Hardening Project, Black Hat, DEF CON)** #weak
  - My experience: None.
  - To work on: watch 2–3 talks to mention (e.g. Liz Rice on containers, a Kubernetes security talk from KubeCon). → [[Mercari - Blog article summaries]]
- **CTF / bug bounty / penetration testing** → [[PortSwigger labs log]] #weak
  - My experience: None.
  - To work on: PortSwigger labs and a few Root-Me / picoCTF web challenges. → [[PortSwigger labs log]]
- **Public cloud (GCP, AWS, Azure)** → [[AWS vs GCP IAM]] #medium
  - My experience: Deploying applications on AWS EC2 at Enedis (Docker containers, sometimes Ansible); VPS hosting on OVH.
  - To work on: GCP basics and the GCP equivalents of what I know on AWS. → [[AWS vs GCP IAM]] · [[GCP IAM]]
- **Containers and orchestration (Docker, Kubernetes)** → [[Container Escapes]] · [[tiny-cni]] #strong
  - My experience: Docker deployments at Enedis; k3s homelab with GitOps; tiny-cni; CKA preparation.
  - To work on: the security side: container escapes, image hardening, runtime detection. → [[Container Escapes]] · [[Container Image Hardening]] · [[Falco]]
- **Security automation and DevSecOps** → [[iOS DevSecOps]] #strong
  - My experience: DevSecOps and governance lead on the iOS project (security pipelines, red team environment, threat model, MASVS audit, SBOM); Checkmarx in CI at Enedis.
  - To work on: automation scripts outside CI (see Security automation). → [[Security Automation]]
- **AI for security operations / protecting AI-driven systems** → [[AI Agent Security]] #medium
  - My experience: llm-assisted-vault (Claude API pipeline), kubectl fine-tuning project, itadaki (Spring AI).
  - To work on: OWASP Top 10 for LLM Applications, securing agents and their tools, Mercari's LLM Key Server article. → [[OWASP Top 10 LLM]] · [[AI Agent Security]] · [[Mercari - LLM Key Server]]
- **Git, dependency management, build and deployment tools** → [[CI-CD Secrets and OIDC]] #strong
  - My experience: GitHub Actions, ArgoCD, Helm, Docker, Bun, Ansible.
  - To work on: dependency pinning and lockfiles from a supply chain angle. → [[SLSA]]
- **Modern web and mobile applications** → [[HTTP Basics]] #medium
  - My experience: Next.js and React (Condensation, React TP), Android app in Kotlin (King of Tokyo), iOS project (DevSecOps side).
  - To work on: the browser security model: cookies, Same-Origin Policy, CORS, CSP. → [[HTTP Basics]] · [[Same-Origin Policy]] · [[CORS]]

## 5. Technologies mentioned
- **GCP** #weak
  - My experience: None.
  - To work on: IAM, service accounts, Workload Identity, GKE security features. → [[GCP IAM]] · [[GKE Security]]
- **Kubernetes** #strong
  - My experience: k3s homelab (ArgoCD, Envoy Gateway, cert-manager, MetalLB, Sealed Secrets), tiny-cni, CKA preparation.
  - To work on: Kubernetes security specifically (see Kubernetes security). → [[Kubernetes Threat Matrix]]
- **Terraform** #weak
  - My experience: None (IaC through Helm, ArgoCD and Ansible).
  - To work on: Terraform basics and its security risks. → [[Terraform Security]]
- **GitHub** #strong
  - My experience: GitHub Actions pipelines, code scanning, secrets in CI.
  - To work on: GitHub org security settings (branch protection, rulesets, token permissions). → [[GitHub Actions Security]]
  

## Links

- [[Mercari Security Engineer Internship JD]]
- [[Mercari interview roadmap]]
- [[STRIDE]]
- [[MASVS Coverage Matrix]]
- [[Security Context]]
- [[iptables Netfilter and masquerade]]
- [[Roadmap préparation entretiens]]
