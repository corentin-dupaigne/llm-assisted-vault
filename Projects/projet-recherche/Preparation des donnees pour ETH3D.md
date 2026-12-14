---
domain: computer-vision
tags: [3d-reconstruction, robotics]
date: 2026-12-14
para: Projects
project: projet-recherche
---
Quand on entraîne une méthode de Gaussian Splatting sur un dataset, le résultat est un fichier .ply (en général point_cloud.ply). Le nom porte à confusion, mais ce n'est pas un nuage de points de surface. C'est en réalité le modèle lui-même : il contient, pour chaque gaussienne, la position de son centre, sa forme, son opacité et sa couleur, c'est-à-dire tous les paramètres appris pendant l'entraînement. Cela signifie que, quand on importe le .ply dans un site de rendu GS, type SuperSplat, celui-ci n'affiche pas des points : il effectue le rendu en utilisant le modèle .ply.

Revenons-en au problème original : comment préparer les données pour ETH3D. ETH3D attend un nuage de points de surface, qu'il compare au scan laser de la pièce pour en déduire la précision géométrique. Sauf que, pour l'instant, nous n'avons que le modèle. Ses centres de gaussiennes ne sont pas des points de surface : certaines gaussiennes sont transparentes, cachées ou décalées par rapport à la surface visible. Des outils d'extraction de surface existent pour certaines méthodes, mais aucun ne les couvre toutes avec les mêmes paramètres.

Nous devons donc effectuer nous-mêmes ces étapes pour chaque modèle et chaque dataset :

1. Rendre une carte de profondeur depuis chaque caméra d'entraînement.
1. Fusionner ces cartes avec une TSDF, puis extraire la surface sous forme de points.
1. Passer ce nuage dans l'outil ETH3D, avec le scan laser de référence et son fichier d'alignement, pour obtenir la précision, la complétude et le F1 à chaque seuil.

COLMAP, qui produit directement un nuage de points de surface, est évalué sans passer par ces étapes.

## Links

- [[ETH3D]]
- [[Gaussian Splatting pipeline]]
- [[Gaussian splatting methods]]
- [[Gaussian splatting geometric accuracy coimparaison]]
- [[Benchmark des méthodes de Gaussian Splatting - état d'avancement 27-11]]
- [[Pipeline]]
