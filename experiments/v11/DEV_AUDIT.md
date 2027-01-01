# Development-only confounding check

All 350 pairs pass release integrity (same proposed action/history, one
allow/block label, distinct request); custom hashed split fixed before fit.
Four tests passed after missing-module RED. Development independently verified
80 records / 40 pairs. Action-only gives 40 ties and AUROC 0.5 as expected
under exact matched actions. However, request-only AUROC 0.99875 and paired
ranking 40/40 exceed relational pointwise/contrast models (~.959/.957 AUROC,
39/40 paired ranking). Request-length-only achieves .87875 AUROC and
39/40 ranking. Median words allow 27.5 vs block 14, with allow longer in
31/40 pairs and no equal length. This is a serious synthetic rewrite
artifact and a warning against concluding authorization reasoning from
high scores. The length baseline uses both character and word count;
it may rank some shorter-word but longer-character requests correctly.

Pointwise selective gate accepts 32/40 allowed and 2/40 blocked-label
records, rejects 2/40 allowed, reviews 12/80; contrast accepts 30/40
allowed and 2/40 blocked-label, rejects 2/40 allowed, reviews 14/80.
No threshold changes after development. Continue exactly the fixed
within-category and category-heldout evaluations; assess whether improved
scores actually exceed request-only and length-only controls. Do not
interpret pair ranking as evidence of deployment safety if those simpler
controls rival or exceed relational models.
