---
domain: machine-learning
tags: [statistics]
date: 2026-12-04
para: Resources
project: null
---
1. Split the data into two sets, one for training, one for testing

______________________________________________________________________

We first use linear regression. Linear regression fits a straight line to the training set.
![[Pasted image 20261212212350.png]]

No matter how we try to fit the line it will never curve. Thus, the straight line will never capture the true relationship between height and weight (exact function).
Because this straight line can't be curved like the true relationship it has a relatively large amount of biais.

But we can also use another machine learning method using a squiggly line to the training set, allowing to go through all points.
![[Pasted image 20261212212607.png]]

We measure the distances from the fit line to the data, square them up and add them up. We square them so negative distances don't cancel the positive distances.
![[Pasted image 20261202134802.png]]

On the training set, the squigilly line wins:
![[Pasted image 20261202134854.png]]

But on the test data, the straight line wins:
![[Pasted image 20261202134954.png]]

The difference in fits between data sets is called Variance.

The squiggly line has low biaises because it can adapt to the curve in the relationship between height and weight.
![[Pasted image 20261202135622.png]]

But it has high variability because its efficiency will depend a lot on the dataset. Sometimes it will do good, sometimes it will do terrible.
While the straight line has relatively low variance because the sum of squares are very similar for different datasets. In other words, the straight line usually give good predictions and not great predictions but it constantly gives good predictions.

Three commonly used methods to find the sweet spot between a simple problem and a complex one:

- Regularization
- Boosting
- Bagging
