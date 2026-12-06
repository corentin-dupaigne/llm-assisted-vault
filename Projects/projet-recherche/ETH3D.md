---
domain: computer-vision
tags: [3d-reconstruction, robotics]
date: 2026-12-06
para: Projects
project: projet-recherche
---
[ETH3D](https://www.eth3d.net/)
[openaccess.thecvf.com/content\_cvpr\_2017/papers/Schops\_A\_Multi-View\_Stereo\_CVPR\_2017\_paper.pdf](https://openaccess.thecvf.com/content_cvpr_2017/papers/Schops_A_Multi-View_Stereo_CVPR_2017_paper.pdf)

---
ETH3D est un outil de benchmark SLAM et Stereo. Dans notre cas seulement le Stereo benchmark nous interesse. Le stereo benchmark contient trois taches :

| Tâche                   | Entrée donnée à la méthode                                 | Résultat attendu                            | Comment c'est noté                                     |
| ----------------------- | ---------------------------------------------------------- | ------------------------------------------- | ------------------------------------------------------ |
| **High-res multi-view** | 14 à 76 photos reflex haute résolution, avec leurs caméras | Un **nuage de points** de la scène          | Comparé au scan laser (accuracy, complétude, F1)       |
| **Low-res many-view**   | Des centaines d'images vidéo basse résolution              | Un **nuage de points** de la scène          | Comparé au scan laser                                  |
| **Two-view stereo**     | **Deux** images côte à côte                                | Une **carte de profondeur** (une seule vue) | Comparée à la profondeur de référence, pixel par pixel |
Dans notre cas nous ecartons entierement two-view car cela ne correspond pas a notre besoin. Notre but est comparer l'accuracy geometrique d'une piece entiere pas seulement de deux images. High-res multi-view correspond le plus a notre besoin etant donne que ses images sont en couleur et de haute qualité, et elle est la plus simple à mettre en œuvre. Low-res many-view peut servir de test supplementaire si le temps ne manque car ses centaines de frames issues d'une vidéo continue sont plus proches de notre future capture, mais ses images en niveaux de gris la limitent à l'évaluation géométrique.

ETH3D fournit les dataset d'entrainement contenant trois elements principaux pour chaque scene (piece ou zone) du dataset :
1. Les photos : prises avec l'appareil reflex
2. La calibration des cameras : pour chaque photo, la position et l'orientation de la camera, et les parametres de l'objectif. Au format COLMAP, en metres.
3. Le scan laser : La forme reelle de la scene, mesuree au scanner Faro

L'outil ETHD3D compare un nuage de points au scan laser pour en deduire la precision geometrique. Comme les caméras sont déjà alignées sur le scan, aucune étape de recalage n'est nécessaire. Notre démarche est donc la suivante : reconstruire chaque scène en 3D avec différentes méthodes de Gaussian Splatting à partir de ses photos, extraire de chaque reconstruction un nuage de points (rendu de cartes de profondeur puis fusion TSDF), et comparer ces nuages de points au scan laser, afin d'identifier la méthode la plus précise géométriquement sur ce dataset et avec notre matériel.

## Links

- [[Gaussian Splatting pipeline]]
- [[Gaussian splatting methods]]
- [[Gaussian splatting geometric accuracy coimparaison]]
- [[Benchmark des méthodes de Gaussian Splatting - état d'avancement 27-11]]
- [[Pipeline]]
- [[Pose estimation]]
