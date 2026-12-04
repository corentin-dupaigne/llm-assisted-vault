---
project: projet-recherche
domain: computer-vision
tags: [3d-reconstruction, robotics]
date: 2026-12-04
para: Projects
---
[NerfBaselines](https://nerfbaselines.github.io/)

______________________________________________________________________

Nerfbaselines est un orchestrateur et benchmarker de methodes gaussian splatting et nerf. Il permet de faciliter l'utilisation de plusieurs methodes gaussian splatting/nerf sur un meme dataset et donc leur comparaison. Il fonctionne en ajoutant une couche d'abstraction qui normalise l'utilisation des differentes methodes en encapsulant les implementations officielles. Son benchmark definit 3 indicateurs de comparaisons. PNSR : l'ecart moyen entre chaque pixel du rendu et le pixel correspondant de la photo, puis convertit en decibels. Plus l'ecart est petit plus le PSNR est eleve. SSIM : au lieu de comparer pixel par pixel cet indicateur compare des petites fenetres (11x11 pixels) sur trois criteres : la luminosite moyenne, le contraste et la structure. Plus il est eleve plus c'est proche de la realite. LPIPS : cet indicateur fonctionne en utilisant des reseaux de neurones qui apprennent a immiter le jugement humain pour ainsi estimer si un humain trouverait les images ressemblantes. Plus le score est bas mieux c'est.

NerfBaselines est un framework qui orchestre et évalue des méthodes de Gaussian Splatting et de NeRF. Il facilite l'utilisation de plusieurs méthodes sur un même dataset, et donc leur comparaison. Il ajoute une couche d'abstraction qui normalise l'utilisation des différentes méthodes en encapsulant leurs implémentations officielles, chacune installée dans un environnement isolé. Il impose un protocole d'évaluation commun (mêmes images de test, même calcul des métriques).

L'évaluation repose sur un principe simple : une partie des photos est mise de côté et n'est pas utilisée pendant l'entraînement. Une fois le modèle 3D reconstruit, on place une caméra virtuelle exactement à la position et selon l'angle de chacune de ces photos, et on génère l'image que le modèle « voit » depuis ce point de vue (le rendu). On compare ensuite ce rendu à la vraie photo prise au même endroit : si le modèle a correctement reconstruit la scène, les deux images doivent se ressembler. Cette comparaison s'appuie sur trois métriques standards, auxquelles s'ajoutent le temps d'entraînement et la mémoire GPU utilisée :

PSNR : écart moyen entre chaque pixel du rendu et le pixel correspondant de la photo, converti en décibels. Plus l'écart est petit, plus le PSNR est élevé.
SSIM : au lieu de comparer pixel par pixel, compare de petites fenêtres (11×11 pixels) selon trois critères : luminosité moyenne, contraste et structure. Il varie de 0 à 1 ; plus il est élevé, plus les structures des deux images sont similaires.
LPIPS : compare les caractéristiques visuelles (formes, textures) extraites des deux images par un réseau de neurones pré-entraîné. Cette mesure, calibrée sur des jugements humains, estime à quel point un humain trouverait les images ressemblantes. Plus le score est bas, meilleur c'est.

## Links

- [[Gaussian Splatting pipeline]]
- [[Gaussian splatting methods]]
- [[Benchmark des méthodes de Gaussian Splatting - état d'avancement 27-11]]
- [[Gaussian splatting geometric accuracy coimparaison]]
- [[capture comparaison]]
