---
domain: mathematics
tags: [statistics, probability, machine-learning]
date: 2026-12-20
para: Resources
project: null
---
![[Pasted image 20261216233304.png]]

- R^2 va de 0 a 1. Il mesure a quel point la droite explique les variations de y.
- **R² = 1 (100 %)** : la droite passe par tous les points, le poids explique entièrement la taille.
- **R² = 0** : la droite ne fait pas mieux que prédire la moyenne. Le poids n'apporte rien.
- **R² = 0,8** : la droite explique 80 % des variations de taille. Les 20 % restants viennent d'autre chose (le bruit, d'autres facteurs).

p value : il mesure a quel point les resultats du R^2 sont lies au hasard ou non (le lien entre la droite et les variations de y).

- p value petite ( < 0,05) : un tel resultat serait tres improbable par hasard, donc le lien est probablement reel. On dit qu'il est statistiquement significatif.
- p-value grande : le resultat pourrait facilement venir du hasard donc on ne peut pas conclure qu'il y a un llien.

## Links

- [[Machine Learning Fundamentals - Bias and Variance]]
- [[Machine Learning Fundamentals - Cross Validation]]
- [[Planning de revisions - Rattrapages Proba Stats]]
