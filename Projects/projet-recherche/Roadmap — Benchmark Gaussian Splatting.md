---
title: Roadmap — Benchmark Gaussian Splatting
projet: AI Reco. of Medical Rooms
tags: [gaussian-splatting, benchmark, roadmap]
date: 2026-11-27
domain: computer-vision
para: Projects
project: projet-recherche
---
# Roadmap — Benchmark Gaussian Splatting

Lié à : [[Rapport benchmark Gaussian Splatting]]

> [!info] Où on en est (27/11)
>
> - ✅ Environnement (WSL2 + NerfBaselines + conda) opérationnel
> - ✅ 3 scènes ETH3D préparées (×4, split 1/8)
> - ✅ 3DGS sur office : métriques visuelles + géométrie
> - ✅ Pipeline géométrique validé (contrôles positifs 98,6 % / 97,2 %)
> - ⏳ Benchmark de nuit lancé : 8 méthodes × 3 scènes (résultats à récupérer)

```mermaid
flowchart LR
    P1[1. Résultats de la nuit] --> P2[2. Géométrie toutes méthodes]
    P2 --> P3[3. Rapport ETH3D]
    P3 --> P4[4. Réunion chercheurs]
    P4 --> P5[5. Capture réelle de la salle]
    P5 --> P6[6. Benchmark sur la salle]
    P6 --> P7[7. Livrable final]
```

______________________________________________________________________

## Phase 1 — Récupérer et vérifier les résultats de la nuit

*Prérequis : accès au PC de bureau*

- [ ] Ouvrir le tableau récapitulatif (méthode × scène × statut)
- [ ] Lister les échecs et leur cause (OOM, installation, autre)
- [ ] Pour chaque OOM : décider → relancer **toutes** les méthodes à plus basse résolution, ou utiliser une machine plus puissante (jamais une résolution différente pour une seule méthode)
- [ ] Vérifier si l'essai *profondeur médiane* et 2DGS demandé avant la nuit a été fait
- [ ] Mettre à jour `CONTEXT.md`

## Phase 2 — Compléter l'évaluation géométrique

*Prérequis : phase 1*

- [ ] Comparer profondeur **moyenne vs médiane** sur 3DGS × office → choisir **une** convention pour toutes les méthodes
- [ ] Écrire les adaptateurs de profondeur manquants
  - [ ] 2DGS
  - [ ] PGSR
  - [ ] GOF
  - [ ] 3DGS-MCMC
  - [ ] Scaffold-GS
  - [ ] gsplat
  - [x] 3DGS / Mip-Splatting (déjà faits)
- [ ] Lancer `eval_geometry.py` sur toutes les combinaisons méthode × scène
- [ ] Contrôle visuel dans CloudCompare (reconstruction superposée au scan) pour au moins la meilleure méthode
- [ ] (Optionnel) Évaluer aussi l'extracteur de mesh natif de 2DGS / PGSR / GOF, en résultat secondaire

## Phase 3 — Rapport sur ETH3D

*Prérequis : phase 2*

- [ ] Générer les figures (noms `fig_0X_…` du rapport) + `hardware.md`
- [ ] Remplir les tableaux de résultats (visuel + géométrie)
- [ ] Graphique qualité visuelle vs précision géométrique
- [ ] Rédiger l'analyse et les limites
- [ ] Choisir les **2–3 meilleures méthodes** à tester sur la salle
- [ ] Citer les sources des figures génériques

## Phase 4 — Versioning et partage

*Peut se faire en parallèle des phases 2–3*

- [ ] Copier `benchmark/` dans le dépôt du groupe, branche `benchmark-eth3d`
- [ ] Vérifier le `.gitignore` (pas de données, checkpoints, `.ply`)
- [ ] Commit + pull request
- [ ] Tester `download_eth3d.sh` de bout en bout (extraction jamais testée)
- [ ] Ajouter `run_all.sh` et les scripts de figures

## Phase 5 — Réunion avec les chercheurs

*Prérequis : phase 3 (au moins résultats partiels)*

- [ ] Présenter pipeline, validation et premiers résultats
- [ ] **Questions à poser**
  - [ ] Précision géométrique nécessaire : 1 cm ? 5 cm ?
  - [ ] PC GPU du labo : disponibilité, carte graphique, VRAM
  - [ ] Accès à la salle d'opération : quand, combien de temps
  - [ ] Mesures de référence possibles : télémètre laser, scan laser ?
  - [ ] Matériel de capture : téléphone, caméra, robot trépied ?
  - [ ] Posters / marqueurs autorisés sur les murs ?

## Phase 6 — Capture réelle de la salle

*Prérequis : phase 5*

**Préparer le protocole**

- [ ] Choisir l'appareil (résolution, possibilité de bloquer l'exposition)
- [ ] Définir la trajectoire (tour complet, plusieurs hauteurs, chevauchement fort)
- [ ] Placer posters / stickers sur les murs blancs
- [ ] Prévoir des **marqueurs de contrôle** avec distances connues → nécessaires pour remettre la reconstruction à l'échelle métrique (COLMAP donne une échelle arbitraire)

**Sur place**

- [ ] Bloquer exposition et balance des blancs
- [ ] Filmer lentement (limiter flou de bougé)
- [ ] Mesurer au télémètre : dimensions de la salle + distances entre marqueurs + quelques objets fixes
- [ ] Photographier les marqueurs et noter les mesures

## Phase 7 — Benchmark sur la salle réelle

*Prérequis : phase 6*

- [ ] Extraire les frames (ffmpeg) et filtrer les images floues
- [ ] COLMAP sur les frames
- [ ] Mise à l'échelle métrique avec les marqueurs (alignement d'échelle, puis vérification)
- [ ] Entraîner les 2–3 meilleures méthodes (sur le PC du labo si besoin)
- [ ] Évaluer
  - [ ] Visuel : PSNR / SSIM / LPIPS sur images de test
  - [ ] Géométrie : erreur sur les cotes mesurées au télémètre
  - [ ] Qualitatif : rendus hors trajectoire (zones peu vues, murs blancs, reflets)
- [ ] Comparer avec le classement ETH3D : est-il confirmé ?

## Phase 8 — Livrable final

*Prérequis : phase 7*

- [ ] Rapport final (ETH3D + salle réelle) avec recommandation argumentée
- [ ] Pipeline reproductible et **open source** pour le client (installation, capture, reconstruction, export)
- [ ] Guide de capture pour le personnel (protocole phase 6)
- [ ] Modèle 3D final de la salle, exporté dans un format exploitable pour la formation

______________________________________________________________________

## Risques et points d'attention

| Risque | Impact | Parade |
|---|---|---|
| Méthodes géométriques trop gourmandes en VRAM | Résultats incomplets | PC du labo ou instance GPU louée (OVH) |
| Peu de vues sur ETH3D | Classement non représentatif de la vidéo | Valider sur la capture réelle (phase 7) |
| Murs blancs sans texture | COLMAP et reconstruction échouent | Posters / marqueurs, trajectoire dense |
| Échelle arbitraire de COLMAP sur la salle | Mesures en mètres impossibles | Marqueurs à distances connues |
| Variations d'exposition (téléphone) | Artefacts, mauvaise géométrie | Exposition bloquée ; PGSR compense |
| Accès à la salle limité | Capture ratée = pas de seconde chance | Protocole préparé et testé avant sur une pièce quelconque |

> [!tip] Répétition générale
> Avant d'aller dans la salle d'opération, faire une capture test complète (phases 6–7) dans une pièce quelconque — salle de cours, appartement — pour valider le protocole.

## Links

- [[Rapport — Benchmark des méthodes de Gaussian Splatting]]
- [[Benchmark des méthodes de Gaussian Splatting - état d'avancement 27-11]]
- [[Geometry benchmark Gaussian Splatting]]
- [[Gaussian splatting methods]]
- [[Gaussian splatting geometric accuracy coimparaison]]
- [[ETH3D]]
- [[Preparation des donnees pour ETH3D]]
- [[Nerf Baselines]]
- [[Pipeline]]
