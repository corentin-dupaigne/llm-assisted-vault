---
domain: machine-learning
tags: [statistics]
date: 2026-12-20
para: Resources
project: null
---
Supervise : On donne des exemples avec la bonne reponse (le label) au modele.
Il y a deux grandes familles de problemes supervises :

- regression : la reponse est un nombre sur une echelle continue par exemple un prix, une taille, une temperatue. Dans ce cas etre proche compte. Predire 210 000 euro pour un appartement qui en vaut 215000 est presque juste, mais 400 000 c'est tres faux. On mesure donc l'erreur par une distance (MSE).
- classification : Ici on predit une categorie(chien, chat ou oiseau, image generee par ia ou non). Ici il n'y a pas de concept de presque juste. C'est soit bon soit faux.
  La distinction compte car selon le type de sortie on change de modele et de fonction de cout.

Non supervise : des donnees sans reponses. Le modele cherche une structure tout seul.

Semi-supervise : peu d'exemples avec reponses et beaucoup sans
Self-supervised : pas de reponses humaines. Le modele fabrique sa propre tache a partir des donees.
Reinforcement : un agent agit et recoit des recompenses ou des penalites.

## Links

- [[Machine Learning Fundamentals - Bias and Variance]]
- [[Machine Learning Fundamentals - Cross Validation]]
- [[Logistic Regression]]
