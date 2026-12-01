<p align="left">
  <img src="https://komarev.com/ghpvc/?username=julien84120-novapve&label=Vues+du+projet&color=blue&style=flat" alt="Compteur de vues" />
</p>

<p align="center">
  <img src="frontend/public/favicon.svg" width="64" alt="NovaPVE" />
</p>

<h1 align="center">NovaPVE</h1>

<p align="center">
  Tableau de bord open-source pour piloter un hyperviseur <b>Proxmox VE</b> et des serveurs <b>Linux / Docker</b>.<br/>
  <i>Open-source dashboard to manage a Proxmox VE hypervisor and Linux / Docker servers.</i>
</p>

<p align="center">
  <b>Langues / Languages :</b> 🇫🇷 Français · 🇬🇧 English · 🇪🇸 Español · 🇩🇪 Deutsch
</p>

![NovaPVE — dashboard](docs/screenshots/dashboard-dark.png)

<p align="center">
  <img src="docs/screenshots/login.png" width="48%" alt="NovaPVE — Connexion" />
  <img src="docs/screenshots/dashboard-light.png" width="48%" alt="NovaPVE — Thème clair" />
</p>

<details>
<summary><b>Voir plus de captures d'écran / More screenshots</b></summary>
<br/>
<p align="center">
  <img src="docs/screenshots/nodes.png" width="48%" alt="Nœuds Proxmox" />
  <img src="docs/screenshots/vms.png" width="48%" alt="Machines virtuelles" />
</p>
<p align="center">
  <img src="docs/screenshots/network.png" width="48%" alt="Réseau" />
  <img src="docs/screenshots/backups.png" width="48%" alt="Sauvegardes" />
</p>
<p align="center">
  <img src="docs/screenshots/alerts.png" width="48%" alt="Alertes" />
  <img src="docs/screenshots/users.png" width="48%" alt="Utilisateurs" />
</p>
</details>

## Fonctionnalités / Features

| Module | Contenu | État |
| --- | --- | --- |
| Interface | React 19 + Vite, Tailwind v4, shadcn/ui, thème sombre/clair, **4 langues (FR / EN / ES / DE)**, recherche globale ⌘K | ✅ |
| Collecte | Backend FastAPI : Proxmox VE (`proxmoxer`, jeton API) + Docker/Linux via SSH (`docker`, `paramiko`), mode démo automatique | ✅ |
| Infrastructure | Pages Nœuds, VMs, LXC, Docker (+ logs), Stockage, Réseau (interfaces, ponts, VLAN, réseaux Docker), Tâches + journal | ✅ |
| Opérations | Actions démarrer/éteindre/redémarrer/forcer l'arrêt, sauvegardes planifiées & immédiates, snapshots (+ restauration avec confirmation) | ✅ |
| Supervision | Historique persistant par hôte (1 h / 24 h / 7 j), 10 règles d'alerte configurables, notifications e-mail, Discord, Telegram, ntfy, webhook | ✅ |
| Sécurité & RBAC | Argon2id, sessions serveur, anti-bruteforce borné, protection SSRF & injection SSH/SMTP, 3 rôles (Lecteur, Opérateur, Administrateur) | ✅ |
| Déploiement | Installation/désinstallation en 1 commande (`install.sh` systemd sur Proxmox & Linux), Docker Compose (+ HTTPS Caddy), mise à jour en 1 clic | ✅ |

## Stack

- **Frontend** : React 19 + Vite, TypeScript, Tailwind CSS v4, shadcn/ui (Radix), Recharts, lucide-react, React Router
- **Backend** : Python 3.11+, FastAPI, `proxmoxer`, `docker`, `paramiko`, géré avec [uv](https://docs.astral.sh/uv/)

---

## Installation

Deux méthodes, au choix. Les deux servent l'interface et l'API sur **un seul port (8080)**.

### A. Installation native (systemd) — Proxmox VE 8/9, Debian 12/13, Ubuntu 22.04/24.04 & Linux

```bash
curl -fsSL https://raw.githubusercontent.com/julien84120/nova-pve/main/install.sh | sudo bash
# ou depuis un clone :
git clone https://github.com/julien84120/nova-pve && cd nova-pve && sudo ./install.sh
```

Le script installe NovaPVE dans `/opt/novapve`, crée l'utilisateur système non privilégié `novapve`,
déploie le service `novapve.service` (durci) et vous guide pour créer le premier compte administrateur.

| Élément | Emplacement / Commande |
| --- | --- |
| Configuration (Proxmox, SSH, port) | `/etc/novapve/novapve.env` → `sudo systemctl restart novapve` |
| Clés SSH (`config`, clé, `known_hosts`) | `/var/lib/novapve/.ssh/` (propriétaire `novapve`, droits `600`) |
| Base de données (comptes, sessions, alertes) | `/var/lib/novapve/data/novapve.db` (droits `600`) |
| Logs | `journalctl -u novapve -f` |
| Administration CLI | `sudo novapve create-admin \| reset-password <user> \| list-users` |
| Mise à jour | relancer le script (`--version v1.0.0` pour une version précise) ou 1 clic dans Paramètres |
| Désinstallation | `sudo ./install.sh --uninstall` (ou `--uninstall --purge` pour supprimer aussi config et données) |

Désinstallation rapide sans clone local :

```bash
curl -fsSL https://raw.githubusercontent.com/julien84120/nova-pve/main/install.sh | sudo bash -s -- --uninstall
# ou avec suppression complète des données et de la configuration :
curl -fsSL https://raw.githubusercontent.com/julien84120/nova-pve/main/install.sh | sudo bash -s -- --uninstall --purge
```

**Sur Proxmox VE**, installez NovaPVE de préférence dans un conteneur LXC dédié plutôt que directement sur l'hyperviseur :

```bash
# Sur l'hôte Proxmox — adaptez l'ID (120), le stockage (local-lvm) et le pont réseau (vmbr0)
pveam update
TPL=$(pveam available --section system | awk '/debian-13-standard/ {print $2}' | tail -n1)
pveam download local "$TPL"
pct create 120 "local:vztmpl/$TPL" --hostname novapve \
  --cores 1 --memory 512 --rootfs local-lvm:4 --net0 name=eth0,bridge=vmbr0,ip=dhcp \
  --unprivileged 1 --features nesting=1 --onboot 1 --start 1
pct exec 120 -- bash -c "apt-get update && apt-get install -y curl && curl -fsSL https://raw.githubusercontent.com/julien84120/nova-pve/main/install.sh | bash"
```

### B. Docker Compose — tout serveur Linux / Docker

```bash
git clone https://github.com/julien84120/nova-pve && cd nova-pve
cp backend/.env.example .env              # complétez Proxmox / SSH
cp deploy/ssh/config.example deploy/ssh/config
cp ~/.ssh/novapve_ed25519 deploy/ssh/     # clé privée dédiée
ssh-keyscan -H 152.70.x.x > deploy/ssh/known_hosts   # vérifiez l'empreinte !
docker compose up -d --build              # → http://<ip>:8080
docker compose logs novapve | grep -A2 jeton         # jeton du premier compte
```

Créer / réinitialiser un compte : `docker compose exec novapve novapve create-admin` (ou `reset-password <utilisateur>`).  
Mise à jour : `git pull && docker compose up -d --build`.  
Désinstallation : `docker compose down -v`.

**HTTPS sur le réseau local** (certificat interne Caddy) :

```bash
echo "NOVA_DOMAIN=novapve.lan" >> .env        # nom résolu par votre DNS local / fichier hosts
echo "NOVA_LISTEN=127.0.0.1" >> .env          # le port 8080 n'est plus exposé, seul Caddy l'est
docker compose --profile https up -d --build  # → https://novapve.lan
```

---

## Sécurité

- **Mots de passe** hachés en **Argon2id** ; 10 caractères minimum, plafond à 256 caractères (protection anti-DoS CPU).
- **Sessions** côté serveur (empreinte SHA-256 en SQLite), cookie `HttpOnly` + `SameSite=Strict` (+ `Secure` en HTTPS) ; expiration après 7 jours ou 24 h d'inactivité ; changer de mot de passe ou de rôle ferme les sessions existantes.
- **Anti-bruteforce borné** : verrouillage exponentiel progressif après 5 échecs (par IP et identifiant) avec éviction mémoire bornée.
- **CSRF** : en-tête `X-Nova-Request: 1` exigé sur toute requête modifiant l'état.
- **Protection SSRF & injections** : validation stricte des URLs de notifications/webhooks (blocage loopback, métadonnées cloud `169.254.0.0/16`, schémas non-HTTP(S), redirections désactivées), validation stricte des jetons Telegram, topics `ntfy`, en-têtes SMTP (anti-injection CRLF) et alias SSH (anti-injection d'options OpenSSH).
- **En-têtes HTTP durcis** : CSP stricte, `X-Frame-Options: DENY`, `nosniff`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`, `Strict-Transport-Security` (en HTTPS) et `Cache-Control: no-store` sur l'API.
- **Premier compte** : créé en CLI ou dans le navigateur avec le jeton à usage unique affiché dans les logs.
- **Principe du moindre privilège** : jeton Proxmox en lecture seule (`PVEAuditor`) par défaut, utilisateur système non-root `novapve`, systemd sandboxing strict et verrouillage atomique (`O_EXCL`) des déclencheurs de mise à jour.
- Pour un accès depuis Internet : passez par un VPN (WireGuard / Tailscale) plutôt que d'exposer le port directement.

---

## Configuration des sources

### 1. Proxmox VE (testé sur 8.x & 9.2) — jeton API en lecture seule

Dans l'interface Proxmox ou en ligne de commande sur le nœud :

```bash
pveum user add novapve@pve --comment "NovaPVE (lecture seule)"
pveum user token add novapve@pve novapve --privsep 1      # affiche le secret (une seule fois)
pveum acl modify / --users novapve@pve --roles PVEAuditor
pveum acl modify / --tokens 'novapve@pve!novapve' --roles PVEAuditor

# Vérification : Sys.Audit doit apparaître pour le jeton
pveum user token permissions novapve@pve novapve --path /nodes
```

> Avec *Privilege Separation*, les droits effectifs du jeton sont l'**intersection** des droits du jeton
> et de ceux de son utilisateur : les **deux** doivent avoir `PVEAuditor` sur `/`.

Puis dans `/etc/novapve/novapve.env` (ou `backend/.env`) :

```ini
PROXMOX_HOST=192.168.1.10
PROXMOX_USER=novapve@pve
PROXMOX_TOKEN_NAME=novapve
PROXMOX_TOKEN_SECRET=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
PROXMOX_VERIFY_SSL=false   # certificat auto-signé par défaut
```

### 1 bis. Autoriser les actions (démarrer, éteindre, sauvegarder, snapshots…)

Ajoutez un rôle opérateur dédié sans retirer `PVEAuditor` :

```bash
pveum role add NovaPVEOperator --privs "VM.PowerMgmt VM.Backup VM.Snapshot VM.Snapshot.Rollback Datastore.AllocateSpace"
pveum acl modify / --users novapve@pve --roles NovaPVEOperator
pveum acl modify / --tokens 'novapve@pve!novapve' --roles NovaPVEOperator
```

> Pour désactiver complètement les actions : `NOVA_ACTIONS=false`.

### 2. Serveur Linux / Docker via SSH

NovaPVE utilise **un alias SSH** défini dans `~/.ssh/config` (`/var/lib/novapve/.ssh/config` en installation native) :

```sshconfig
Host nova-docker
    HostName 192.168.1.20
    User ubuntu
    IdentityFile ~/.ssh/novapve_ed25519
    IdentitiesOnly yes
```

```bash
ssh-keygen -t ed25519 -f ~/.ssh/novapve_ed25519 -C novapve
ssh-copy-id -i ~/.ssh/novapve_ed25519.pub nova-docker
sudo -u novapve ssh -F /var/lib/novapve/.ssh/config nova-docker 'docker version --format {{.Server.Version}}'
```

Puis dans la configuration :

```ini
DOCKER_SSH_HOST=nova-docker
DOCKER_DISPLAY_NAME=linux-docker
```

---

## Développement / Development

```bash
# Terminal 1 — API (http://127.0.0.1:8000/api/docs avec NOVA_API_DOCS=true)
cd backend
uv sync
cp .env.example .env
uv run novapve serve

# Terminal 2 — interface (http://localhost:5173, /api proxifié vers :8000)
cd frontend
npm install
npm run dev
```

Sans `.env` complété, chaque source passe automatiquement en **mode démo** (badge « Données fictives »).  
Tests : `cd backend && uv run ruff check . && uv run pytest` · `cd frontend && npm run lint && npm run build`.

---

## Utilisateurs, rôles & notifications

| Rôle | Permissions |
| --- | --- |
| **Lecteur** | Consultation complète (tableaux de bord, VMs, LXC, Docker, sauvegardes, alertes, journal) |
| **Opérateur** | + démarrer / arrêter, sauvegarder, snapshots, logs Docker, acquitter les alertes |
| **Administrateur** | + comptes utilisateurs, règles d'alerte, canaux de notification, mise à jour système |

Canaux de notification pris en charge : **E-mail SMTP**, **Discord**, **Telegram**, **ntfy** et **Webhook JSON** (Home Assistant, n8n, Gotify…).

## Licence

MIT — voir [LICENSE](LICENSE).
