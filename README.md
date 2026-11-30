# pi-ops-cluster

Home lab GitOps for a three-node k3s cluster: Hailo LLM chat, Argo CD, Prometheus, Grafana, Loki, Alertmanager, and MLflow.

Host OS work (users, sudo, NTP, SSH keys, DietPi) lives in a **local** git repo, `lab-tools`, with no GitHub remote. This public repo is the Argo source of truth.

## Hardware

| Host | Role |
|---|---|
| `pi-cluster` | k3s control plane (Pironman 5). Grok, Slate MCP, and Ansible MCP run here. |
| `argo-pi` | k3s worker. Prometheus, Grafana, Loki, Alertmanager, MLflow. |
| `ai-pi` | k3s worker + Hailo-10H AI HAT. `hailo-genai.service` and Open WebUI. |
| `pi-hole` | Pi Zero 2 W on argo-pi ethernet. Chrony NTP, node_exporter, blackbox. Not a k3s node. |

Remote access is Tailscale MagicDNS.

## Chat

- Hailo: `qwen2.5-coder:1.5b` on the Hailo HAT (`hailo-ollama` on `ai-pi:8000`)
- Samsung: `qwen2.5-coder:3b` Q4 on host Ollama (`samsung:11434`, outside k3s)
- Embeddings: `nomic-embed-text` on ai-pi host Ollama (`ai-pi:11434`). RAG only — not a chat model.
- UI: Open WebUI NodePort **30081** — http://pi-cluster.tail021710.ts.net:30081
- Argo app: `hailo-qwen` (namespace `hailo-llm`). The Argo app name stays `hailo-qwen`; the chat objects stay `open-webui`.

## Observability

| Thing | URL / port |
|---|---|
| Grafana | http://pi-cluster.tail021710.ts.net:30300 |
| asset temperature | Grafana → Lab → **asset temperature** (pironman, argo-pi, ai-pi, pi-zero, samsung; alert at 70 °C for 2 minutes on any of them) |
| SSH logins | Grafana → Lab → **SSH logins**. Promtail ships `ssh.service` journal from the three k3s nodes. |
| Loki | Grafana Explore → Loki. Promtail on the three k3s nodes ships pod logs and SSH journal. |

Argo apps: `pi-cluster-root`, `hailo-qwen`, `observability`, `loki`, `promtail`, `mlflow`.

## MLflow

Tracking UI and model registry on **argo-pi** (sqlite + 10 Gi local-path PVC).

- UI: http://pi-cluster.tail021710.ts.net:30500
- Clients set `MLFLOW_TRACKING_URI=http://pi-cluster.tail021710.ts.net:30500`
- Argo app: `mlflow` (namespace `mlflow`)

Samsung CPU jobs and the host `qwen2.5-coder:3b` are clients of this server, not the server itself. Pause the 3B when Jellyfin is transcoding.

## Ansible in this repo

Public `site.yml` only deploys the discreet **healthcheck** timer to the three k3s nodes (`roles/healthcheck` plus its jinja template).

```bash
ansible-playbook site.yml
```

`mcp-ansible/` is the MCP server (`lab-ansible`) that wraps `ansible` / `ansible-playbook`. Check mode by default. It can run this public healthcheck playbook or host-ops playbooks from the local `lab-tools` tree.

## Sibling projects (this repo may refer to them)

- **lab-tools** (local only) — sudoers, Pi Zero NTP, dedicated SSH key, host systemd units, inventory.
- **slate-mcp** (https://github.com/Dimitrensen/slate-mcp) — shared blackboard MCP on `pi-cluster`. Independent repo. This cluster can use Slate; Slate must not depend on this repo.
