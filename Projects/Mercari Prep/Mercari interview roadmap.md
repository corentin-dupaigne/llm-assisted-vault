---
domain: mobile-security
tags: [security, owasp, kubernetes, networking, interviews, mercari, roadmap]
date: 2026-12-28
para: Projects
project: Mercari Prep
---


> [!info] How to use this roadmap
> - Blocks are sorted **by priority**. Do all the essential parts first, then the recommended ones; do the bonus parts only if you have time left.
> - Each `[[link]]` is a note to create in your vault. In each note: **definition → how it works → attack → defense → concrete example**. In the interview you will almost always be asked "how would you fix it?".
> - Time estimates include reading, note-taking and some practice.
> - Do not put any HackerRank question or answer in your notes: Mercari asked candidates not to share the test content. Only the topics matter.

> [!summary] Estimated total time
> | Priority | Time |
> |---|---|
> | Essential | **~40.5 h** |
> | Recommended | ~19 h |
> | Bonus | ~8.5 h |
> | **Total** | **~68 h** |
>
> **If you are short on time**: do the essential parts of blocks 1, 2, 6, 8, 13 and 14 (~22.5 h).

## Overview

| #   | Block                                               | Essential | Recommended | Bonus | Total |
| --- | --------------------------------------------------- | --------- | ----------- | ----- | ----- |
| 0   | [[#0. Understand the role and Mercari]]             | 1.5 h     | –           | –     | 1.5 h |
| 1   | [[#1. Web and mobile application security (OWASP)]] | 6 h       | 5 h         | 4 h   | 15 h  |
| 2   | [[#2. Identity: sessions, OAuth 2.0, OIDC, JWT]]    | 4 h       | 1.5 h       | –     | 5.5 h |
| 3   | [[#3. Applied cryptography]]                        | 2 h       | 1.5 h       | 3 h   | 6.5 h |
| 4   | [[#4. Networking and network security]]             | 1.5 h     | 1 h         | –     | 2.5 h |
| 5   | [[#5. Linux and container isolation]]               | 2 h       | 1 h         | –     | 3 h   |
| 6   | [[#6. Kubernetes and GKE security]]                 | 3.5 h     | 3.5 h       | –     | 7 h   |
| 7   | [[#7. Supply chain, CI/CD and IaC]]                 | 3 h       | 1 h         | –     | 4 h   |
| 8   | [[#8. Detection and log analysis]]                  | 3 h       | 0.5 h       | –     | 3.5 h |
| 9   | [[#9. Google Cloud IAM]]                            | 1 h       | 0.5 h       | 1.5 h | 3 h   |
| 10  | [[#10. Threat modeling and secure design]]          | 2 h       | 0.5 h       | –     | 2.5 h |
| 11  | [[#11. AI security]]                                | –         | 1.5 h       | –     | 1.5 h |
| 12  | [[#12. Coding, SQL and automation]]                 | 5 h       | 0.5 h       | –     | 5.5 h |
| 13  | [[#13. Projects and behavioral interview]]          | 4 h       | –           | –     | 4 h   |
| 14  | [[#14. Mock interviews]]                            | 2 h       | 1 h         | –     | 3 h   |

Hub note to create: [[Mercari - MOC]] (one page that links all the notes below).

---

## 0. Understand the role and Mercari
**1.5 h — essential**

### 0.1 The role and the team — 0.5 h (essential)
- [x] Reread the job description and highlight every technology and responsibility (monitoring and log analysis, threat modeling, automation, web and mobile testing, GCP, Kubernetes, Terraform).
- [x] For each responsibility, write down a related example from your own experience.
- [x] Know the 4 teams (Threat Detection and Response, Platform Security, Product Security, Enterprise Security) and be able to explain your team choice.
- Job description: [[Mercari Security Engineer Internship JD]]
- Note: [[Mercari - Annotated job description]]

### 0.2 Mercari engineering blog — 1 h (essential)
Read each one and summarize it in 3 lines (what they did, why, what you think of it):
- [ ] [Tales of OIDC & OAuth Security: What It Takes to Trust a Token](https://engineering.mercari.com/en/blog/entry/20251221-tales-of-oidc-oauth-security-what-it-takes-to-trust-a-token) (Product Security, Dec 2025)
- [ ] [Removing GitHub PATs and Private Keys From Google Cloud: Extending Token Server to Google Cloud](https://engineering.mercari.com/en/blog/entry/20241203-token-server-google-cloud) (right at the core of Platform Security)
- [ ] [LLM Key Server: Providing Secure and Convenient Access to Internal LLM APIs](https://engineering.mercari.com/en/blog/entry/20251202-llm-key-server) (GitHub Actions OIDC → internal server)
- [ ] The intern article on extending the Kubernetes threat matrix with Falco (already read, see 6.1)
- [ ] Browse recent Security / Platform team posts on https://engineering.mercari.com/en/blog/
- Note: [[Mercari - Blog article summaries]]

> [!tip] Why it pays off
> Being able to say "I read your article on the Token Server, and I found it interesting that…" shows your motivation better than any "Why Mercari" answer.

---

## 1. Web and mobile application security (OWASP)
**15 h — essential 6 h · recommended 5 h · bonus 4 h**
*The core of the test, and your weakest area in theory.*

### 1.1 Web fundamentals — 1 h (essential)
- HTTP request/response cycle, methods, status codes, important headers.
- Cookies: the `HttpOnly`, `Secure`, `SameSite` (Strict/Lax/None), `Domain` and `Path` attributes, and what each one is for.
- **Same-Origin Policy**: what it blocks and what it does not block.
- **CORS**: simple and preflight requests, common misconfigurations (`Access-Control-Allow-Origin: *` with credentials, reflected origin).
- **Security headers**: CSP, HSTS, `X-Content-Type-Options`, `X-Frame-Options` / `frame-ancestors`.
- Notes: [[HTTP Basics]] · [[Cookies and attributes]] · [[Same-Origin Policy]] · [[CORS]] · [[Security Headers]]

### 1.2 Injection — 1.5 h (essential)
- **SQL injection**: in-band, blind (boolean-based, time-based), authentication bypass. Defense: prepared statements, ORM, least privilege on the database account. Why manual escaping is not enough.
- **OS command injection**: shell metacharacters. Defense: do not call the shell, pass arguments as an array (`exec.Command` in Go).
- The common principle: **mixing data and code**.
- Notes: [[SQL Injection]] · [[Command Injection]] · [[Prepared Statements]]

### 1.3 XSS — 1 h (essential)
- Reflected, stored and DOM-based types, and what the attacker can do (session theft, actions on behalf of the victim).
- Defenses: output encoding based on context (HTML, attribute, JS, URL), CSP, `HttpOnly` cookies, frameworks that escape by default, and why `dangerouslySetInnerHTML` / `innerHTML` are dangerous.
- Notes: [[XSS]] · [[Content Security Policy]]

### 1.4 Access control and files — 1 h (essential)
- **Broken Access Control** (OWASP #1): IDOR, horizontal or vertical privilege escalation, checks done only on the client side.
- **Path traversal and LFI/RFI**: `../`, encodings (URL, double encoding), why blocklist filters and non-recursive replacements fail, truncation in older languages.
- Defenses: allowlist, canonicalization (`realpath` / `filepath.Clean`, then a prefix check), deny by default, server-side access control on every request.
- Notes: [[Broken Access Control]] · [[IDOR]] · [[Path Traversal and LFI]]

### 1.5 CSRF, SSRF and redirects — 1 h (essential)
- **CSRF**: why the browser sends cookies automatically. Defenses: anti-CSRF token, `SameSite`, checking the `Origin` header.
- **SSRF**: the server calls a URL supplied by the attacker. The cloud case is **very important for you**: the metadata server (`169.254.169.254`, `metadata.google.internal`), which lets an attacker steal service account credentials. Defenses: allowlist, blocking internal IPs, IMDSv2, and the `Metadata-Flavor` header on GCP.
- **Open redirect**: why it is serious when combined with OAuth (see block 2).
- Notes: [[CSRF]] · [[SSRF]] · [[Open Redirect]]

### 1.6 Other classic vulnerabilities — 1 h (recommended)
- Insecure deserialization, XXE, file upload (extension, MIME type, execution), SSTI (server-side template injection).
- Notes: [[Insecure Deserialization]] · [[XXE]] · [[File Upload Vulnerabilities]] · [[SSTI]]

### 1.7 OWASP Top 10:2025 overview — 0.5 h (essential)
- Know the 10 categories and be able to give **one example and one defense** for each.
- Changes since 2021: two new categories, **A03 Software Supply Chain Failures** and **A10 Mishandling of Exceptional Conditions**, and SSRF merged into another category. A01 is still Broken Access Control.
- Note: [[OWASP Top 10 2025]] (a table: category → example → defense)

### 1.8 Practice — 3 h (recommended)
- [ ] PortSwigger Academy: 2–3 "Apprentice" labs per topic (SQLi, XSS, CSRF, path traversal, access control, SSRF).
- [ ] Bonus: OWASP Juice Shop running locally (in your homelab, which also makes a good talking point).
- Note: [[PortSwigger labs log]]

### 1.9 Mobile security — 1 h (recommended)
- The OWASP **MASVS** (requirements) and **MASTG** (testing guide) standards.
- Main risks: insecure local storage (secrets in the app, Keychain and Keystore), network communication (certificate pinning), authentication, reverse engineering, deep links.
- Link it to your [[iOS DevSecOps]] project.
- Note: [[Mobile Security - MASVS]]

### Bonus — 4 h
- A few chapters of *Real-World Bug Hunting* (Peter Yaworski) to have real examples to talk about (2 h).
- A few web challenges on [Root-Me](https://www.root-me.org/) or [picoCTF](https://picoctf.org/) (2 h): the posting lists CTFs as a preferred skill, and it gives you concrete experience to mention.

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Course and labs | [PortSwigger Web Security Academy](https://portswigger.net/web-security) | **The** free reference, recommended everywhere. Each topic has an explanation and labs |
| Reference | [OWASP Top 10:2025](https://owasp.org/Top10/2025/) | The official list |
| Defenses | [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/) | Concrete defenses for each vulnerability, ideal for answering "how would you fix it?" |
| Attacker side | [HackTricks](https://book.hacktricks.wiki/) | Encyclopedia of pentest techniques |
| Videos | PwnFunction (YouTube) | Short animated videos on XSS, CSRF, SSRF, deserialization, very clear |
| Videos | LiveOverflow (YouTube) | To understand how an attacker thinks |
| Practice | [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/) | Intentionally vulnerable application |
| Learning path | TryHackMe: "OWASP Top 10" rooms and the "Jr Penetration Tester" path | Guided, beginner-friendly |
| Book | *Real-World Bug Hunting* (No Starch) | Real bug bounty cases |
| Mobile | [OWASP MAS (MASVS and MASTG)](https://mas.owasp.org/) | The reference for mobile security |

---

## 2. Identity: sessions, OAuth 2.0, OIDC, JWT
**5.5 h — essential 4 h · recommended 1.5 h**
*A topic from the test **and** the subject of a recent Mercari article.*

### 2.1 Sessions and authentication — 0.5 h (essential)
- Server-side session (opaque ID) vs self-contained token (JWT): pros and cons, revocation.
- What makes a session ID secure: cryptographic randomness, length, rotation after login (session fixation), expiry.
- Why encoding (base64) is **not** encryption or a signature.
- Password storage: see 3.3.
- Notes: [[Session Management]] · [[Session Fixation]]

### 2.2 OAuth 2.0 flows — 1 h (essential)
- Roles: resource owner, client, authorization server, resource server.
- **Authorization Code + PKCE** (the recommended flow today, even for confidential clients). You have already implemented PKCE: prepare a clear explanation of `code_verifier` and `code_challenge`.
- **Client Credentials** (machine to machine), **Device Code**, **Refresh Token** (rotation).
- **Implicit** and **Password**: why they are deprecated (token in the URL, leaks through history and the `Referer` header).
- Notes: [[OAuth 2.0]] · [[PKCE]] · [[OAuth - Deprecated flows]]

### 2.3 OpenID Connect — 0.5 h (essential)
- OAuth is for **authorization**; OIDC adds **authentication**: `id_token`, the `openid` scope, `nonce`, the UserInfo endpoint, discovery (`.well-known/openid-configuration`), JWKS.
- Notes: [[OpenID Connect]] · [[id_token vs access_token]]

### 2.4 JWT — 1 h (essential)
- Structure: header.payload.signature, base64url-encoded, **not encrypted**.
- Full validation: signature, expected `alg`, `iss`, `aud`, `exp`, `nbf`.
- Attacks: `alg: none`, RS256/HS256 confusion, tampered `kid`, missing `aud` check.
- Notes: [[JWT]] · [[JWT Attacks]]

### 2.5 OAuth/OIDC attacks and defenses — 1 h (essential)
- Missing `state` → CSRF on the callback; missing `nonce` → replay.
- Loose `redirect_uri` validation (prefix or suffix matching, open redirect) → stolen code or token.
- Token leakage (logs, `Referer`), wrong `aud` accepted ("confused deputy").
- Read the full Mercari article and connect it to your notes.
- Notes: [[OAuth Attacks]] · [[Mercari - OIDC OAuth article]]

### 2.6 Practice — 1.5 h (recommended)
- [ ] PortSwigger labs on [OAuth](https://portswigger.net/web-security/oauth) and [JWT](https://portswigger.net/web-security/jwt).
- [ ] Decode a few tokens on jwt.io and identify each field.

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Video | "OAuth 2.0 and OpenID Connect (in plain English)" — Nate Barbettini (OktaDev, YouTube) | **The** video recommended everywhere to understand OAuth and OIDC in 1 hour |
| Article | [Mercari — Tales of OIDC & OAuth Security](https://engineering.mercari.com/en/blog/entry/20251221-tales-of-oidc-oauth-security-what-it-takes-to-trust-a-token) | Their view of the topic, and a ready-made talking point |
| Article | [Mercari — Applying OAuth 2.0 and OIDC to first-party services](https://engineering.mercari.com/en/blog/entry/20230130-applying-oauth-2-0-and-oidc-to-first-party-services) | How their identity platform is built |
| Standard | [RFC 9700 — OAuth 2.0 Security Best Current Practice](https://www.rfc-editor.org/rfc/rfc9700) | The reference for best practices (attack sections) |
| Portal | [oauth.net](https://oauth.net/2/) | Clear summaries of each flow and extension |
| Labs | PortSwigger OAuth and JWT | Hands-on practice of the attacks |
| Book | *OAuth 2 in Action* (Manning) | If you want to go deeper |

---

## 3. Applied cryptography
**6.5 h — essential 2 h · recommended 1.5 h · bonus 3 h**
*The goal is not the math, but knowing **which primitive to use for what**.*

### 3.1 Primitives and their role — 1 h (essential)
- **Hash** (integrity without a key), **MAC / HMAC** (integrity and authenticity with a shared key), **signature** (authenticity and non-repudiation with a private key), **encryption** (confidentiality).
- Classic pitfalls: concatenating fields without a delimiter or length encoding before a hash or MAC (ambiguity), non-constant-time comparison (timing attack), length extension on `hash(secret || message)` and why HMAC avoids it.
- Notes: [[Hash vs MAC vs Signature]] · [[HMAC]] · [[Timing Attacks]]

### 3.2 Symmetric and asymmetric encryption — 1 h (recommended)
- AES and its modes: why ECB is bad, authenticated encryption (GCM), never reuse a nonce.
- RSA and ECC, Diffie-Hellman key exchange, forward secrecy.
- Notes: [[Symmetric Encryption]] · [[Asymmetric Encryption]] · [[AEAD and GCM]]

### 3.3 Password storage — 0.5 h (recommended)
- Why a fast hash (SHA-256) is not suitable; salt, cost factor; bcrypt, scrypt, Argon2id.
- Note: [[Password Hashing]]

### 3.4 TLS and PKI — 1 h (essential)
- The TLS 1.3 handshake step by step, certificates and the chain of trust, certificate authorities, Certificate Transparency.
- **mTLS** (useful for service meshes and service-to-service communication in Kubernetes).
- Notes: [[TLS 1.3 Handshake]] · [[PKI and certificates]] · [[mTLS]]

### Bonus — 3 h
- Cryptopals, set 1 (in Go, which also doubles as coding practice).

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Free book | [Crypto 101](https://www.crypto101.io/) | Practical introduction, aimed at developers |
| Book | *Serious Cryptography*, 2nd ed. (J.-P. Aumasson) | The modern reference on applied crypto |
| Course | Cryptography I — Dan Boneh (Stanford, Coursera) | The reference course, if you want the theory |
| Visual | [The Illustrated TLS 1.3 Connection](https://tls13.xargs.org/) | Every byte of the handshake explained |
| Challenges | [Cryptopals](https://cryptopals.com/) | Breaking misused crypto, highly regarded in the security community |
| Videos | Computerphile (YouTube): hashing, TLS, Diffie-Hellman | Short, clear explanations |

---

## 4. Networking and network security
**2.5 h — essential 1.5 h · recommended 1 h**
*Your strong area: review it so you can explain it clearly.*

### 4.1 Refresher — 0.5 h (recommended)
- OSI / TCP-IP model, TCP vs UDP, handshake, DNS (resolution, record types), NAT.
- Notes: [[OSI Model]] · [[DNS]] · [[TCP Handshake]]

### 4.2 Firewalls and segmentation — 0.5 h (essential)
- Stateless firewall, stateful firewall, **NGFW** (application-layer inspection, application identification, IPS); WAF; segmentation, DMZ, zero trust (BeyondCorp, which comes from Google).
- Notes: [[Firewalls and NGFW]] · [[WAF]] · [[Zero Trust]]

### 4.3 Troubleshooting an outage — 1 h (essential)
- Layer-by-layer method: "is the problem affecting all users or only some of them?", isolate the segment, link or device at fault.
- Tools: `ping`, `traceroute`/`mtr`, `dig`, `ss`, `tcpdump`, and monitoring (SNMP, metrics).
- Prepare **one real example** from Enedis or your homelab.
- Notes: [[Network troubleshooting method]] · [[SNMP]]

### 4.4 Network attacks — 0.5 h (recommended)
- MITM, ARP spoofing, DNS poisoning, DDoS, port scanning.
- Note: [[Network Attacks]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Website | [Cloudflare Learning Center](https://www.cloudflare.com/learning/) | Short explanations on DDoS, DNS, WAF, zero trust |
| Free book | [High Performance Browser Networking](https://hpbn.co/) (Ilya Grigorik) | TCP, TLS and HTTP from a performance angle, free online |
| Zines | [Julia Evans — wizardzines](https://wizardzines.com/) (Networking, DNS, tcpdump) | Very clear, perfect for quick reviews |
| Book | *Computer Networking: A Top-Down Approach* (Kurose & Ross) | The classic textbook, as a reference |

---

## 5. Linux and container isolation
**3 h — essential 2 h · recommended 1 h**
*You have a head start thanks to tiny-cni: link each concept to what you built.*

### 5.1 Namespaces and cgroups — 0.5 h (recommended)
- The 7–8 namespaces and what each one isolates; cgroups v2 and resource limits.
- Notes: [[Linux Namespaces]] · [[cgroups]] · link to [[tiny-cni]]

### 5.2 Hardening mechanisms — 1 h (essential)
- **Capabilities** (`CAP_SYS_ADMIN`, `CAP_NET_ADMIN`, `CAP_NET_RAW`…), **seccomp**, **AppArmor/SELinux**, `no_new_privs`, user namespaces / rootless containers.
- Notes: [[Linux Capabilities]] · [[seccomp]] · [[AppArmor and SELinux]]

### 5.3 Container escapes — 1 h (essential)
- `privileged` containers, mounting the runtime socket (`docker.sock`, `containerd.sock`), `hostPath`, sharing host namespaces (`hostPID`, `hostNetwork`), reading `/proc` (environment variables), kernel vulnerabilities.
- For each case: how the attacker escapes, how to detect it, how to prevent it.
- Note: [[Container Escapes]]

### 5.4 Image hardening — 0.5 h (recommended)
- Distroless or minimal images, non-root user, read-only filesystem, vulnerability scanning, pinning by digest.
- Note: [[Container Image Hardening]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Book | *Container Security* — Liz Rice (O'Reilly) | The reference, short and very clear |
| Talk | "Containers from Scratch" — Liz Rice (YouTube) | Building a container in Go live, perfect for you |
| Zine | *How Containers Work* — Julia Evans | Quick review |
| Reference | HackTricks: Docker and container breakout sections | Escape techniques |

---

## 6. Kubernetes and GKE security
**7 h — essential 3.5 h · recommended 3.5 h**
*The core of the Platform Security team, and your biggest advantage over other candidates.*

### 6.1 Threat matrices — 1.5 h (essential)
- [ ] Read the **Microsoft Threat Matrix for Kubernetes**: the tactics (initial access → execution → persistence → privilege escalation → … → impact) and 2–3 techniques per tactic.
- [ ] Browse the **MITRE ATT&CK Containers** matrix and see what it adds.
- [ ] Reread the Mercari article (intern + Falco): which techniques they added and how they detect them.
- Notes: [[Kubernetes Threat Matrix]] · [[MITRE ATT&CK Containers]] · [[Mercari - Falco threat matrix article]]

### 6.2 RBAC and service accounts — 1 h (essential)
- Role/ClusterRole and their bindings, least privilege; dangerous verbs (`escalate`, `bind`, `impersonate`, `create pods`, `get secrets`, `nodes/proxy`).
- Service account tokens: projected, time-limited, `automountServiceAccountToken: false`.
- Notes: [[Kubernetes RBAC]] · [[Service Account Tokens]] · [[RBAC - Dangerous verbs]]

### 6.3 Admission control — 0.5 h (essential)
- **Pod Security Standards** (privileged, baseline, restricted) and Pod Security Admission; admission webhooks; policy as code with **OPA Gatekeeper** or **Kyverno**.
- Notes: [[Pod Security Standards]] · [[Admission Controllers]] · [[OPA Gatekeeper and Kyverno]]

### 6.4 NetworkPolicy — 0.5 h (essential)
- Default deny, ingress and egress rules, and the fact that the CNI enforces them (link to your work on Cilium and tiny-cni).
- Note: [[NetworkPolicy]]

### 6.5 Secrets — 0.5 h (recommended)
- Kubernetes Secrets are base64-encoded, **not encrypted**; etcd encryption at rest (KMS); External Secrets Operator, Google Secret Manager, Sealed Secrets.
- Note: [[Kubernetes Secrets Management]]

### 6.6 GKE specifics — 1 h (recommended, essential if Platform Security is your top team)
- **Workload Identity Federation for GKE** (no service account keys in pods), private cluster and authorized networks, **Binary Authorization**, Shielded GKE Nodes, Container-Optimized OS nodes, Autopilot, auto-upgrades, the metadata server and how it is protected.
- Notes: [[GKE Security]] · [[GKE Workload Identity]] · [[Binary Authorization]]

### 6.7 Runtime detection — 0.5 h (recommended)
- Falco (rules, syscall events, limits and bypasses), Kubernetes audit logs, eBPF.
- Notes: [[Falco]] · [[Kubernetes Audit Logs]]

### 6.8 Practice — 1.5 h (recommended)
- [ ] 3–4 **Kubernetes Goat** scenarios in your homelab (escape, RBAC, secrets, NetworkPolicy).
- [ ] Run `kube-bench` (CIS Benchmark) on your cluster and fix 2–3 findings. **This makes an excellent interview story.**
- Note: [[Kubernetes Goat log]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Matrix | [Microsoft Threat Matrix for Kubernetes](https://microsoft.github.io/Threat-Matrix-for-Kubernetes/) | The basis of the Mercari article |
| Matrix | [MITRE ATT&CK — Containers](https://attack.mitre.org/matrices/enterprise/containers/) | The industry reference |
| Book | *Hacking Kubernetes* — Andrew Martin & Michael Hausenblas (O'Reilly) | The reference book on K8s attacks and defenses |
| Labs | [Kubernetes Goat](https://madhuakula.com/kubernetes-goat/) | Intentionally vulnerable cluster, highly recommended |
| Guide | Kubernetes Hardening Guide (NSA/CISA) | The most cited hardening guide |
| Docs | [Kubernetes — Security concepts](https://kubernetes.io/docs/concepts/security/) | Official |
| Docs | [GKE — Harden your cluster's security](https://cloud.google.com/kubernetes-engine/docs/how-to/hardening-your-cluster) | Google's official checklist, **read this first** |
| List | OWASP Kubernetes Top 10 | Overview of the risks |
| Course | CKS prep: Kim Wüstkamp's course (freeCodeCamp, YouTube), KodeKloud CKS, the killer.sh simulator | The CKS curriculum maps almost exactly to this role |
| Docs | [Falco](https://falco.org/docs/) | Runtime detection |

---

## 7. Supply chain, CI/CD and IaC
**4 h — essential 3 h · recommended 1 h**
*Software Supply Chain Failures is now OWASP #3, and it is a central topic for Platform Security.*

### 7.1 CI/CD risks — 0.5 h (essential)
- Read the **OWASP Top 10 CI/CD Security Risks**: insufficient flow control, poisoned pipeline execution, credential hygiene, third-party dependencies, etc.
- Note: [[OWASP Top 10 CI-CD Risks]]

### 7.2 Secrets and identity in CI — 1 h (essential)
- The problem with PATs and long-lived keys, **OIDC between GitHub Actions and GCP** (Workload Identity Federation), Mercari's Token Server.
- GitHub Actions security: `pull_request_target`, minimal `GITHUB_TOKEN` permissions, pinning actions by SHA, self-hosted runners.
- Notes: [[CI-CD Secrets and OIDC]] · [[GitHub Actions Security]] · [[Mercari - Token Server]]

### 7.3 Artifact integrity — 0.5 h (essential)
- **SLSA** (levels, provenance), signing with **Sigstore/cosign**, **SBOM**, verification at admission (link to Binary Authorization in 6.6).
- Notes: [[SLSA]] · [[Sigstore and cosign]] · [[SBOM]]

### 7.4 Scanning tools — 0.5 h (essential)
- SAST, DAST, SCA, secret scanning, image scanning: what each finds and misses, false positives.
- **Your Checkmarx experience at Enedis**: prepare 2 examples of fixed findings (the type of flaw, the fix, how you kept it from coming back).
- Notes: [[SAST DAST SCA]] · [[Enedis - Checkmarx findings]]

### 7.5 IaC security — 1 h (recommended)
- Terraform state (it contains secrets: encrypted backend, restricted access), policy as code (Checkov, Trivy, OPA/Conftest), plan reviews, configuration drift.
- Note: [[Terraform Security]]

### 7.6 Vulnerability management — 0.5 h (essential)
- The cycle: detection → triage (true or false positive) → prioritization → fix → verification.
- Prioritizing: the CVSS score, but also real exploitability (EPSS, the CISA KEV list), exposure and asset criticality.
- Working with developers: explain the risk, suggest a fix, set a deadline based on severity.
- **This is exactly what you do with Checkmarx at Enedis**: prepare this story.
- Notes: [[Vulnerability Management]] · [[CVSS and EPSS]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| List | [OWASP Top 10 CI/CD Security Risks](https://owasp.org/www-project-top-10-ci-cd-security-risks/) | The reference framework |
| Article | [Mercari — Token Server on Google Cloud](https://engineering.mercari.com/en/blog/entry/20241203-token-server-google-cloud) | Exactly the team's work |
| Standard | [SLSA](https://slsa.dev/) | The supply chain integrity framework (backed by Google) |
| Docs | [Sigstore](https://www.sigstore.dev/) | Artifact signing |
| Docs | GitHub Docs: "Security hardening for GitHub Actions" | Official best practices |
| Docs | Google Cloud: Workload Identity Federation (with GitHub Actions) | The replacement for service account keys |

---

## 8. Detection and log analysis
**3.5 h — essential 3 h · recommended 0.5 h**
*Listed in the internship topics and responsibilities, and the work of a whole team (Threat Detection and Response).*

### 8.1 Log sources — 0.5 h (essential)
- What each source contains and what you can detect in it: GCP Cloud Audit Logs (Admin Activity, Data Access), Kubernetes audit logs, the GitHub audit log, application logs, network logs (VPC Flow Logs).
- What to log (who, what, when, from where, with what result) and what must never be logged (secrets, personal data).
- Notes: [[Security log sources]] · [[GCP Cloud Audit Logs]] · link to [[Kubernetes Audit Logs]]

### 8.2 SIEM and detection-as-code — 1 h (essential)
- What a SIEM does: collection, normalization, correlation, alerting.
- **Detection-as-code**: rules versioned in Git, reviewed and tested like code, deployed through CI. Very close to your DevOps profile.
- The **Sigma** format: structure of a rule (log source, detection criteria, condition, level) and why a tool-agnostic format is useful.
- Map each rule to a MITRE ATT&CK technique to measure coverage.
- Notes: [[SIEM]] · [[Detection as Code]] · [[Sigma Rules]]

### 8.3 Alert quality and automated response — 0.5 h (essential)
- False positives and false negatives, alert fatigue, how to tune a rule (thresholds, exclusions, added context).
- **SOAR**: automating alert enrichment and first actions (disable an account, open a ticket), and what AI can add (triage, incident summaries).
- Notes: [[Alert Tuning]] · [[SOAR]]

### 8.4 Practice — 1 h (essential)
- [ ] Write 2 Sigma rules: brute force on a login, and creation of a ClusterRoleBinding to `cluster-admin`.
- [ ] Write a SQL query that spots an anomaly in a log table (login from a new country, spike of 403 errors for one user).
- [ ] Add a security alert to your homelab Grafana: it makes a concrete interview story.
- Note: [[Detection log]]

### 8.5 Dashboards — 0.5 h (recommended)
- What a security dashboard should show (trend of findings, ATT&CK coverage, time to remediate), building on your Grafana experience.
- Note: [[Security Dashboards]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Rules | [SigmaHQ](https://github.com/SigmaHQ/sigma) | The reference repository of Sigma rules, to see real rules |
| Rules | [Elastic detection-rules](https://github.com/elastic/detection-rules) | A complete detection-as-code example (rules, tests, CI) |
| Matrix | [MITRE ATT&CK](https://attack.mitre.org/) | To map detections to attack techniques |
| Docs | Google Cloud: Cloud Audit Logs | What GCP logs and how to read it |
| Practice | TryHackMe: "SOC Level 1" path | Guided log and alert analysis |
| Blog | Mercari engineering blog, security posts | Their real approach to detection |

---

## 9. Google Cloud IAM
**3 h — essential 1 h · recommended 0.5 h · bonus 1.5 h**
*You come from AWS: learn the GCP equivalents.*

### 9.1 IAM and service accounts — 1 h (essential)
- Organization → folders → projects hierarchy, policy inheritance; basic, predefined and custom roles; principals.
- Service accounts: keys (to avoid), impersonation, `iam.serviceAccountUser` and `iam.serviceAccountTokenCreator` as privilege escalation paths.
- AWS → GCP mapping table: IAM role ↔ service account, STS AssumeRole ↔ impersonation, etc.
- Notes: [[GCP IAM]] · [[GCP Service Accounts]] · [[AWS vs GCP IAM]]

### 9.2 Organization-wide guardrails — 0.5 h (recommended)
- Organization Policies, VPC Service Controls, Cloud Audit Logs, Security Command Center.
- Note: [[GCP Org Policies and VPC-SC]]

### Bonus — 1.5 h
- [Thunder CTF](https://thunder-ctf.cloud/) (a GCP security CTF).

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Docs | Google Cloud IAM overview and service account best practices | Official |
| CTF | [Thunder CTF](https://thunder-ctf.cloud/) | Hands-on GCP security |
| Reference | HackTricks Cloud: GCP section | Privilege escalation paths |

---

## 10. Threat modeling and secure design
**2.5 h — essential 2 h · recommended 0.5 h**
*For open questions like "how would you secure X?".*

### 10.1 Method — 0.5 h (essential)
- Adam Shostack's 4 questions: *What are we working on? What can go wrong? What are we going to do about it? Did we do a good job?*
- **STRIDE** (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege), trust boundaries, defense in depth, least privilege.
- Notes: [[Threat Modeling]] · [[STRIDE]] · [[Defense in Depth]]

### 10.2 Design exercises — 1.5 h (essential)
Practice out loud, 20 min each, with a diagram:
- [ ] "Secure a CI/CD pipeline that deploys to GKE."
- [ ] "A pod has been compromised. How do you limit the damage and how do you detect it?"
- [ ] "How do you distribute secrets to applications in a multi-team cluster?"
- [ ] "Threat model your homelab."
- Note: [[Security Design - Exercises]]

### 10.3 Incident response — 0.5 h (recommended)
- The phases (preparation, detection, containment, eradication, recovery, post-mortem), and why logs matter.
- Note: [[Incident Response]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Book | *Threat Modeling: Designing for Security* — Adam Shostack | The reference |
| Guide | OWASP Threat Modeling Cheat Sheet | Short, practical version |
| Free book | *Building Secure and Reliable Systems* (Google, [sre.google/books](https://sre.google/books/)) | Security as seen by Google SRE, **perfect for your career goal** |

---

## 11. AI security
**1.5 h — recommended**
*Mentioned three times in the posting: possible research topic, best practices to write, AI to automate security.*

### 11.1 Risks of LLM applications — 0.5 h (recommended)
- The OWASP Top 10 for LLM Applications: prompt injection (direct and indirect), sensitive information disclosure, unchecked use of outputs, excessive agent permissions, data poisoning.
- The parallel with classic injection: data and instructions are mixed again.
- Notes: [[OWASP Top 10 LLM]] · [[Prompt Injection]]

### 11.2 Securing AI agents and tools — 0.5 h (recommended)
- Least privilege for an agent's tools, human approval for sensitive actions, isolation, API key management (see the Mercari LLM Key Server article), logging of calls.
- Notes: [[AI Agent Security]] · [[Mercari - LLM Key Server]]

### 11.3 AI for security — 0.5 h (recommended)
- Uses: alert triage, incident summaries, assisted code review. Limits: hallucinations, sensitive data sent to a third party.
- Prepare your own view: one use you find valuable and one risk you would watch.
- Note: [[AI for Security Operations]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| List | [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/) | The reference on LLM risks |
| Article | [Mercari — LLM Key Server](https://engineering.mercari.com/en/blog/entry/20251202-llm-key-server) | A real case at Mercari, written by the AI Security team |
| Framework | [MITRE ATLAS](https://atlas.mitre.org/) | The ATT&CK equivalent for AI systems |
| Labs | [PortSwigger — Web LLM attacks](https://portswigger.net/web-security/llm-attacks) | Hands-on prompt injection in a web application |
| Game | Gandalf (Lakera) | A quick, telling prompt injection game |

---

## 12. Coding, SQL and automation
**5.5 h — essential 5 h · recommended 0.5 h**
*For a security role, coding is usually easy to medium. The goal is to keep in shape, not to level up.*

### 12.1 Keep the basics fresh — 1.5 h (essential)
- Hash maps, strings, two pointers, sliding window, stack. 5–6 problems from your NeetCode list that you already solved, **redone without help** and explained out loud.
- Note: [[LeetCode - Patterns]] (link to your [[NeetCode 150]] note)

### 12.2 Parsing and logs, security flavor — 1 h (essential)
- The most likely type of exercise for a security role: parsing logs, detecting brute force (N failures in T seconds), validating an IP or a URL, counting events per time window.
- Problems: Validate IP Address, Subdomain Visit Count, Logger Rate Limiter, Design Hit Counter.
- Note: [[Coding - Parsing and logs]]

### 12.3 Bit manipulation — 0.5 h (recommended)
- AND, OR, XOR, shifts, highest set bit, counting set bits. Problems: Number of 1 Bits, Counting Bits, Single Number.
- Note: [[Bit Manipulation]]

### 12.4 SQL — 0.5 h (essential)
- `JOIN`, `GROUP BY` / `HAVING`, date filters, window functions. 5 problems from the SQL 50 study plan.
- Note: [[SQL - Refresher]]

### 12.5 Security automation — 2 h (essential)
- The posting asks for scripts for compliance checks, asset inventory reconciliation and alerting.
- The typical pattern: query an API (GitHub, GCP, Kubernetes) → compare the actual state with a policy → produce an alert or a report.
- [ ] Write a Go or Python script that lists GitHub repositories without branch protection, or pods in your cluster without `runAsNonRoot`.
- [ ] Bonus: run it as a CronJob in your homelab, with an alert.
- Notes: [[Security Automation]] · [[Security scripts]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| List | NeetCode 150 / NeetCode Roadmap | Your current base |
| Study plan | [LeetCode — SQL 50](https://leetcode.com/studyplan/top-sql-50/) | The standard SQL plan |
| Repo | liquidslr/leetcode-company-wise-problems (Mercari folder) | Problems tagged Mercari |
| Platform | HackerRank | The platform they use |

---

## 13. Projects and behavioral interview
**4 h — essential**
*For an internship, this is often where the decision is made.*

### 13.1 Pitch — 0.5 h (essential)
- [ ] 2-minute introduction in English: background, apprenticeship at Enedis, what draws you to platform security, why Mercari.
- Note: [[Personal pitch EN]]

### 13.2 Project deep dives — 1.5 h (essential)
For each one: problem → technical choices → difficulty → result → **what you would do differently** → **security angle**.
- [ ] [[tiny-cni]] (network isolation, namespaces, what a malicious pod could do)
- [ ] [[Homelab]] (GitOps, secrets, observability, hardening; your Grafana monitoring also supports the detection topic)
- [ ] [[pomopensource]] (an app with real users, monitored in Grafana)
- [ ] [[Enedis - Checkmarx findings]] and the AWS deployments
- [ ] [[iOS DevSecOps]] (security pipelines, red team environment)
- Note: [[Projects - Deep dives]]

### 13.3 STAR stories mapped to Mercari's principles — 1.5 h (essential)
- Prepare 4–5 stories (Situation, Task, Action, Result), mapped first to the **Engineering Principles** in the posting:
  - **Solve Through Mechanisms**: automating instead of redoing things by hand (tools for the Enedis lab, homelab GitOps, systematic fixing of Checkmarx findings). **The principle that fits your profile best.**
  - **Grow Together**: sharing what you know (onboarding docs at Enedis, your blog, interviewing candidates).
  - **Collaborate Openly**: teamwork, a disagreement handled openly (EPITA team projects).
  - **Passion For The Product**: a project you built because you believed in it (pomopensource, which has real users).
- Also keep the company values in mind: Go Bold, All for One, Be a Pro.
- Also prepare: a failure, a disagreement, something you learned very fast.
- Notes: [[STAR stories]] · [[Mercari - Values and principles]]

### 13.4 Questions to ask them — 0.5 h (essential)
- Examples: what an intern would work on, how the Platform Security team works with other teams, how they measure impact, what their biggest security challenge is right now.
- Above all: "Which team is an intern assigned to, and how is the topic chosen?"
- Note: [[Mercari - Questions to ask]]

### Recommended resources
| Type | Resource | Why |
|---|---|---|
| Website | [mercan](https://mercan.mercari.com/en/) (Mercari's internal media) and the careers page | Culture, values, employee stories |
| Guide | [Tech Interview Handbook — Behavioral](https://www.techinterviewhandbook.org/behavioral-interview/) | STAR method and classic questions |

---

## 14. Mock interviews
**3 h — essential 2 h · recommended 1 h**

- [ ] **Mock 1 (essential, 1 h)**: security concepts (blocks 1 to 3), in English, with me as the interviewer.
- [ ] **Mock 2 (essential, 1 h)**: project deep dive and design (blocks 6, 7, 8, 10).
- [ ] **Mock 3 (recommended, 1 h)**: behavioral and coding, ideally with a real person (an EPITA classmate, or interviewing.io).
- After each mock: write the questions you missed in [[Mock interviews - Feedback]] and review the matching notes.

---

## Checklist before the interview
- [ ] Smooth 2-minute pitch in English
- [ ] OWASP Top 10:2025: one example and one defense for each category
- [ ] Able to draw the Authorization Code + PKCE flow and name 3 OAuth attacks
- [ ] Able to explain hash, MAC and signature with an example each
- [ ] Kubernetes threat matrix: 1 technique per tactic, with its detection and prevention
- [ ] Able to explain how I would write, test and tune a detection rule
- [ ] The 4 Engineering Principles, with a story for each
- [ ] Able to explain my team choice
- [ ] 3 Mercari blog articles read and summarized
- [ ] 4–5 STAR stories ready
- [ ] 3 questions to ask them
- [ ] Mic, camera and connection tested; Tokyo time checked (UTC+9, i.e. 8 hours ahead of Paris in winter)

## Links

- [[Mercari Security Engineer Internship JD]]
- [[Mercari - Annotated job description]]
- [[MASVS Coverage Matrix]]
- [[STRIDE]]
- [[Networking - TLS]]
- [[Networking - TCP handshake]]
- [[Networking - HTTP request end to end]]
- [[Networking - DNS resolution]]
- [[Roadmap préparation entretiens]]
