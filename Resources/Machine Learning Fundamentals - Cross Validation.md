---
domain: machine-learning
tags: [statistics]
date: 2026-12-04
para: Resources
project: null
---
We're trying to predict if a patient has a heart disease based on variables (the blue ones).
![[Pasted image 20261212213528.png]]

First we have to decide which machine learning method would be the best.

We could use Logistic Regression or K nearest neighbors, or support vector machines (SVM) or many others.

![[Pasted image 20261212213545.png]]

To decide which one to chose we can use cross-validation method which will allow us to compare different machine learning methods and anticipate on how well they will work in practise.

We need to do two things with our date.

1. Estimate the parameters for the machine learning methods (training the algorithm)
![[Pasted image 20261212213624.png]]

2. Then we need to evaluate how well the machine learning methods works (testing the algorithm).

A good method would be to use 75% person for training and 25% of the data for the testing.

## Links

- [[Machine Learning Fundamentals - Bias and Variance]]
