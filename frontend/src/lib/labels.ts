import type { Lang } from "@/i18n/translations"

/** Libellés lisibles des types de tâches Proxmox les plus courants. */
const TASK_LABELS: Record<string, Record<Lang, string>> = {
  vzdump: { fr: "Sauvegarde", en: "Backup", es: "Copia de seguridad", de: "Backup" },
  qmstart: { fr: "Démarrage VM", en: "VM start", es: "Inicio de VM", de: "VM-Start" },
  qmstop: { fr: "Arrêt forcé VM", en: "VM stop", es: "Parada forzada VM", de: "VM-Zwangsstopp" },
  qmshutdown: { fr: "Extinction VM", en: "VM shutdown", es: "Apagado de VM", de: "VM-Herunterfahren" },
  qmreboot: { fr: "Redémarrage VM", en: "VM reboot", es: "Reinicio de VM", de: "VM-Neustart" },
  qmsuspend: { fr: "Suspension VM", en: "VM suspend", es: "Suspensión de VM", de: "VM-Ruhezustand" },
  qmresume: { fr: "Reprise VM", en: "VM resume", es: "Reanudación de VM", de: "VM-Fortsetzen" },
  qmigrate: { fr: "Migration VM", en: "VM migration", es: "Migración de VM", de: "VM-Migration" },
  qmsnapshot: { fr: "Snapshot VM", en: "VM snapshot", es: "Instantánea VM", de: "VM-Snapshot" },
  qmclone: { fr: "Clonage VM", en: "VM clone", es: "Clonación de VM", de: "VM-Klonen" },
  qmcreate: { fr: "Création VM", en: "VM creation", es: "Creación de VM", de: "VM-Erstellung" },
  qmdestroy: { fr: "Suppression VM", en: "VM destroy", es: "Eliminación de VM", de: "VM-Löschung" },
  vzstart: { fr: "Démarrage CT", en: "CT start", es: "Inicio de CT", de: "CT-Start" },
  vzstop: { fr: "Arrêt forcé CT", en: "CT stop", es: "Parada forzada CT", de: "CT-Zwangsstopp" },
  vzshutdown: { fr: "Extinction CT", en: "CT shutdown", es: "Apagado de CT", de: "CT-Herunterfahren" },
  vzreboot: { fr: "Redémarrage CT", en: "CT reboot", es: "Reinicio de CT", de: "CT-Neustart" },
  vzcreate: { fr: "Création CT", en: "CT creation", es: "Creación de CT", de: "CT-Erstellung" },
  vzmigrate: { fr: "Migration CT", en: "CT migration", es: "Migración de CT", de: "CT-Migration" },
  vncproxy: { fr: "Console VNC", en: "VNC console", es: "Consola VNC", de: "VNC-Konsole" },
  termproxy: { fr: "Terminal", en: "Terminal", es: "Terminal", de: "Terminal" },
  aptupdate: { fr: "Mise à jour APT", en: "APT update", es: "Actualización APT", de: "APT-Update" },
  startall: { fr: "Démarrage global", en: "Start all", es: "Iniciar todo", de: "Alle starten" },
  stopall: { fr: "Arrêt global", en: "Stop all", es: "Detener todo", de: "Alle stoppen" },
  imgdel: { fr: "Suppression d'image", en: "Image delete", es: "Eliminación de imagen", de: "Image löschen" },
  download: { fr: "Téléchargement", en: "Download", es: "Descarga", de: "Download" },
}

export const taskLabel = (type: string, lang: Lang) => TASK_LABELS[type]?.[lang] ?? type

const ROOTFS_LABELS: Record<Lang, string> = {
  fr: "Système",
  en: "System",
  es: "Sistema",
  de: "System",
}

/** Traduit les types de stockage Proxmox en libellés courts. */
export const STORAGE_TYPES: Record<string, string> = {
  dir: "Directory",
  lvm: "LVM",
  lvmthin: "LVM-Thin",
  zfspool: "ZFS",
  zfs: "ZFS over iSCSI",
  nfs: "NFS",
  cifs: "SMB/CIFS",
  pbs: "Proxmox Backup",
  rbd: "Ceph RBD",
  cephfs: "CephFS",
  iscsi: "iSCSI",
  btrfs: "Btrfs",
  rootfs: "System",
}

export function storageTypeLabel(type: string, lang: Lang): string {
  if (type === "rootfs") return ROOTFS_LABELS[lang] ?? "System"
  return STORAGE_TYPES[type] ?? type
}
