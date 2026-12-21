# Checked learning pilot • 21 December 2026

Use the 238 PubMed training records only for representation learning and label acquisition. Start with 48 shuffled records (seed 73), add two rounds of 32 records selected by uncertainty and compare same-budget random sampling. Replay all acquired labels. Compare masked context features and a simulator-derived language augmentation on the same selected examples. Test directed role binding with fixed prior spans too.

Choose rollback using the 23 PubMed validation records only. Require no decrease in exact qualified tuple F1, triple F1 and condition span F1 and at least one improvement. Keep all alternatives for audit. No model predictions as labels. No production changes.

Report exact span, link, directed triple and qualified tuple counts on the previously inspected 100 PubMed sentences. Reserve SciClaim CORD train_pos_cord_117 for external development evaluation only, report available original text separately (40 records). Check training overlap. These are publicly available data and prior exposure cannot be ruled out. No claim of sealed confirmation. Estimate transfer using matched extraction arms, not simulator fit. Test a deliberate bad update and replay rollback. Simulations cover ideal optics and mechanics only. No real instrument measurements.
