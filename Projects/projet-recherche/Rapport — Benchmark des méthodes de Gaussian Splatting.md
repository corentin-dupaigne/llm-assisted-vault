---
title: Rapport — Benchmark des méthodes de Gaussian Splatting
projet: AI Reco. of Medical Rooms
tags: [gaussian-splatting, benchmark, rapport, eth3d]
statut: brouillon
date: 2026-11-27
domain: computer-vision
para: Projects
project: projet-recherche
---
# Rapport — Benchmark des méthodes de Gaussian Splatting

> [!abstract] Résumé
> *À rédiger en dernier (5–6 lignes) : objectif, données, méthodes testées, meilleure méthode visuelle, meilleure méthode géométrique, recommandation.*

______________________________________________________________________

## 1. Objectif

Comparer des méthodes **open source** de Gaussian Splatting pour reconstruire des salles d'opération vides à partir de vidéo, selon deux critères :

| Critère | Question | Métriques |
|---|---|---|
| **Qualité visuelle** | Le rendu ressemble-t-il aux vraies photos ? | PSNR, SSIM, LPIPS |
| **Précision géométrique** | La reconstruction est-elle fidèle aux dimensions réelles ? | Accuracy, complétude, F1 (vs scan laser) |
| Coût | Est-ce utilisable avec notre matériel ? | Temps d'entraînement, VRAM |

> [!important] Critère prioritaire
> La **précision géométrique** est le critère principal : le client a besoin d'une salle fidèle aux dimensions réelles, pas seulement d'un beau rendu.

______________________________________________________________________

## 2. Outils

- **NerfBaselines** (v1.2.12) — lance les implémentations officielles de chaque méthode avec un protocole d'évaluation identique.
  - Limite : ne mesure que la qualité d'image → évaluation géométrique ajoutée par nous.
- **Open3D** (v0.18.0) — fusion TSDF des cartes de profondeur.
- **ETH3D multi-view-evaluation** — outil officiel de comparaison au scan laser.

______________________________________________________________________

## 3. Données — ETH3D

- Dataset public : photos reflex haute résolution + **scan laser de référence** (Faro Focus X 330, précision millimétrique).
- Poses de caméra déjà alignées sur le scan, **en mètres** → aucun recalage nécessaire.
- Partie utilisée : *High-res multi-view*, training set.

| Scène | Images | Type | Particularité |
|---|---|---|---|
| office | 26 | intérieur | peu de texture, peu de vues |
| delivery_area | 44 | intérieur | |
| terrains | 42 | intérieur | panneaux texturés sur murs blancs |

> [!note] Écarté
> Version *Low-res many-view* (rig vidéo) : niveaux de gris + fisheye, non représentative.

![[fig_01_office_photo_et_scan.png]]
*Figure 1 — Photo de la scène office et scan laser de référence.*

______________________________________________________________________

## 4. Configuration matérielle et logicielle

| Élément | Valeur |
|---|---|
| GPU | NVIDIA RTX 3070, 8 Go (~6 Go utilisables, bureau Windows ≈ 2,2 Go) |
| CPU | Intel i5-10600KF @ 4,1 GHz |
| RAM | 32 Go (15 Go visibles dans WSL) |
| Système | Windows + WSL2 (Ubuntu) |
| Driver / CUDA | 581.29 / CUDA ≤ 13.0 |
| Python | 3.10.12 |
| NerfBaselines | 1.2.12 (backend conda) |
| Open3D | 0.18.0 |

> [!warning] Impact sur les résultats
> Temps et VRAM dépendent de cette machine. La limite de VRAM impose la réduction de résolution (section 5).

______________________________________________________________________

## 5. Protocole

- **Résolution** : images réduites ×4 (~1550 px de large), **identique pour toutes les méthodes**.
- **Split train/test** : 1 image sur 8 en test, identique pour toutes les méthodes.
- **Hyperparamètres** : valeurs par défaut de chaque méthode (pas de réglage par scène).

| Scène | Train | Test | Résolution |
|---|---|---|---|
| office | 22 | 4 | 1555×1036 |
| delivery_area | 38 | 6 | 1552×1034 |
| terrains | 36 | 6 | 2 caméras (tailles proches) |

![[fig_02_split_train_test.png]]
*Figure 2 — Répartition des images d'entraînement et de test.*

______________________________________________________________________

## 6. Pipeline

```mermaid
flowchart LR
    A[Photos ETH3D] --> B[Préparation<br/>×4 + split]
    B --> C[Entraînement<br/>NerfBaselines]
    C --> D[Rendu des vues test]
    D --> E[PSNR / SSIM / LPIPS]
    C --> F[Cartes de profondeur]
    F --> G[Fusion TSDF<br/>Open3D]
    G --> H[Nuage de points]
    H --> I[Comparaison au scan<br/>outil ETH3D]
    I --> J[Accuracy / Complétude / F1]
```

### 6.1 Préparation des données

- Réduction ×4 des images, mise à l'échelle des paramètres de caméra.
- Vérification : erreur de reprojection divisée exactement par 4,00.

### 6.2 Entraînement

- Chaque méthode est optimisée **par scène** à partir des photos d'entraînement et de leurs poses (30 000 itérations pour 3DGS).

![[fig_03_entrainement_iterations.png]]
*Figure 3 (optionnelle) — Évolution du rendu au fil de l'entraînement.*

### 6.3 Évaluation visuelle

- Rendu depuis les caméras de test (jamais vues à l'entraînement), comparaison à la vraie photo.

![[fig_04_photo_rendu_erreur.png]]
*Figure 4 — Vraie photo de test / rendu / carte d'erreur.*

### 6.4 Cartes de profondeur

- Pour chaque caméra d'entraînement, on rend la **distance** (en mètres) au lieu de la couleur, avec le même rasterizer.
- Pixels peu opaques (α < 0,5) ignorés.
- Profondeur moyenne vs médiane : *à compléter*.

![[fig_00_exemple_depth_map.png]]
*Figure 5a — Principe : une image et sa carte de profondeur (illustration générique, valeurs relatives).*

![[fig_05_profondeur_rendue_vs_reference.png]]
*Figure 5b — Photo / profondeur rendue / profondeur de référence ETH3D (en mètres).*

### 6.5 Fusion TSDF

- Grille de voxels de **1 cm**, troncature **4 cm**.
- Chaque caméra « vote » pour les voxels proches de la surface qu'elle voit (devant / derrière) ; moyenne sur toutes les vues ; la surface est là où la moyenne passe par zéro.

![[fig_06_nuage_tsdf.png]]
*Figure 6 — Nuage de points issu de la fusion TSDF.*

### 6.6 Comparaison au scan laser

| Métrique | Question | Calcul |
|---|---|---|
| Accuracy | Ce que j'ai reconstruit est-il juste ? | % de mes points à moins du seuil du scan |
| Complétude | Ai-je tout reconstruit ? | % des points du scan à moins du seuil de ma reconstruction |
| F1 | Les deux à la fois | Moyenne harmonique |

Seuils : 1, 2, 5, 10, 20, 50 cm.

![[fig_07_reconstruction_vs_scan_erreur.png]]
*Figure 7 — Reconstruction superposée au scan, colorée selon l'erreur (cm).*

______________________________________________________________________

## 7. Validation du pipeline

| Contrôle | Attendu | Obtenu (F1 à 1 cm) |
|---|---|---|
| Scan laser seul dans l'outil ETH3D | ≈ 100 % | **98,6 %** |
| Profondeur parfaite (issue du scan) + notre fusion TSDF | ≈ 100 % | **97,2 %** |
| Échelle / repère (points COLMAP vs scan) | ≈ 1 cm | **1,0 cm** médian |

> [!success] Conclusion
> Le pipeline de mesure est fiable : un mauvais score reflète la méthode testée, pas un bug.

______________________________________________________________________

## 8. Méthodes testées

| Méthode | Catégorie | Principe |
|---|---|---|
| 3DGS | Référence | Ellipsoïdes 3D optimisés pour reproduire les photos |
| 2DGS | Géométrie | Disques plats posés sur les surfaces |
| PGSR | Géométrie | Gaussiennes planes + cohérence de profondeur multi-vues, compensation d'exposition |
| GOF | Géométrie | Champ d'opacité, surface extraite au changement d'opacité |
| 3DGS-MCMC | Visuel | Ajout / retrait probabiliste des gaussiennes |
| Scaffold-GS | Visuel | Gaussiennes organisées autour de points d'ancrage |
| Mip-Splatting | Visuel | 3DGS + filtrage anti-crénelage |
| gsplat | Implémentation | Réécriture optimisée de 3DGS |

______________________________________________________________________

## 9. Résultats

### 9.1 Qualité visuelle

| Méthode | Scène | PSNR ↑ | SSIM ↑ | LPIPS ↓ | Temps | VRAM | Statut |
|---|---|---|---|---|---|---|---|
| 3DGS | office | 17,41 | 0,827 | 0,371 | 30,6 min | ~3,8 Go | OK |
| 2DGS | office | | | | | | |
| PGSR | office | | | | | | |
| GOF | office | | | | | | |
| 3DGS-MCMC | office | | | | | | |
| Scaffold-GS | office | | | | | | |
| Mip-Splatting | office | | | | | | |
| gsplat | office | | | | | | |
| … | delivery_area | | | | | | |
| … | terrains | | | | | | |

### 9.2 Précision géométrique (F1)

| Méthode | Scène | 1 cm | 2 cm | 5 cm | 10 cm | 20 cm | 50 cm |
|---|---|---|---|---|---|---|---|
| 3DGS | office | 2,8 % | 5,2 % | 10,4 % | 16,9 % | 28,9 % | 59,4 % |
| 2DGS | office | | | | | | |
| PGSR | office | | | | | | |
| GOF | office | | | | | | |

![[fig_08_graphique_resultats.png]]
*Figure 8 — Comparaison des méthodes (qualité visuelle vs précision géométrique).*

### 9.3 Analyse

- **3DGS sur office** : fort sur-apprentissage (PSNR ≈ 41,5 en train vs 17,4 en test) ; profondeurs ~22 % trop courtes à cause d'artefacts flottants semi-transparents → géométrie très mauvaise.
- *À compléter avec les autres méthodes.*

______________________________________________________________________

## 10. Limites

- **Peu de vues par scène** (22–38) : les métriques visuelles mesurent surtout la robustesse en vues éparses, différente d'une capture vidéo.
- **4 à 6 images de test** : petites différences de PSNR non significatives.
- **Résolution réduite ×4** imposée par la VRAM (identique pour toutes les méthodes).
- **Hyperparamètres par défaut** : les chiffres ne sont pas comparables à ceux des articles.
- **Extraction de géométrie** : dépend du choix de profondeur (moyenne / médiane) et des paramètres TSDF, identiques pour toutes les méthodes.
- **Scènes ETH3D ≠ salle d'opération** (murs blancs, surfaces réfléchissantes, éclairage opératoire).

______________________________________________________________________

## 11. Conclusion et suite

> [!todo] À compléter
>
> - Meilleure méthode géométrique : …
> - Meilleure méthode visuelle : …
> - Recommandation : …

**Prochaines étapes**

- [ ] Compléter l'évaluation géométrique de toutes les méthodes
- [ ] Retenir les 2–3 meilleures
- [ ] Tester sur une vraie capture vidéo de la salle
- [ ] Contrôle par mesures au télémètre laser (cotes de la salle)

**Questions ouvertes pour les chercheurs**

- Quelle précision géométrique est nécessaire (1 cm ? 5 cm ?)
- Disponibilité et configuration du PC GPU du laboratoire
- Accès à la salle avec mesures de référence

______________________________________________________________________

## Annexes

### A. Reproduire le benchmark

- Code : dépôt du groupe, dossier `benchmark/` (branche `benchmark-eth3d`)
- `download_eth3d.sh` → `prepare_eth3d.py` → `run_all.sh` → `eval_geometry.py`
- Sous WSL : `source scripts/env.sh` (exporte `LD_LIBRARY_PATH=/usr/lib/wsl/lib`)

### B. Problèmes rencontrés

- Installation conda : `conda develop` manquant dans Miniforge → installer `conda-build`.
- LPIPS sous WSL : `ConnectionError` trompeuse, bibliothèque CUDA introuvable → `LD_LIBRARY_PATH=/usr/lib/wsl/lib`.
- VRAM non mesurée par NerfBaselines sous WSL → `run_with_vram.sh`.
- Outil ETH3D : CMake force C++11, PCL exige C++14+ → patch d'une ligne.

### C. Glossaire

- **Carte de profondeur** (*depth map*) : image dont chaque pixel contient une distance au lieu d'une couleur.
- **TSDF** (*Truncated Signed Distance Function*) : grille de voxels où chaque voxel stocke sa distance signée à la surface ; la surface est là où elle vaut zéro.
- **Sur-apprentissage** (*overfitting*) : le modèle reproduit les images d'entraînement mais généralise mal aux nouvelles vues.
- **PSNR / SSIM / LPIPS** : similarité pixel à pixel / structurelle / perceptuelle entre deux images.

### D. Sources des figures génériques

- Figure 5a : *à citer*

## Links

- [[Benchmark des méthodes de Gaussian Splatting - état d'avancement 27-11]]
- [[Gaussian Splatting pipeline]]
- [[Gaussian splatting methods]]
- [[Gaussian splatting geometric accuracy coimparaison]]
- [[Geometry benchmark Gaussian Splatting]]
- [[ETH3D]]
- [[Nerf Baselines]]
- [[Preparation des donnees pour ETH3D]]
- [[Pipeline]]
