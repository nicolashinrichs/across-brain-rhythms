# Bibliometric sensitivity check without the two generic Cluster B terms

Written by code/revision/04_sensitivity_no_generic_terms.py (offline, frozen 2,199-record corpus, no records added, no query rerun). Full query = the v0.4 Cluster B query as reported. Without generic terms = the same query without "neural synchronisation", "neural synchronization" and "neural coupling": 305 Cluster B papers matched only by these terms leave the corpus, and 18 boundary papers matched on the B side only by them become Cluster A papers. The full-query column reproduces results.json (asserted in the script). The main analysis and figures are unchanged.

Precision audit (ratings by N.H.; Supplementary Appendix A.1): of the 27 sampled papers matched only by the generic terms, 23 were within-brain and 4 inter-brain.

## Which conclusions hold

| Conclusion | Full query | Without generic terms |
|---|---|---|
| Both clusters grow (2010-2024 fit, lower 95% limit above 0) | holds | holds |
| Cluster B grows faster than Cluster A (point estimates) | holds | holds |
| Cluster B outnumbers Cluster A in every year from 2023 | holds | does not hold |
| Boundary set is small and mostly from 2019 on | holds | holds |
| Raw counts: B cites A more often than A cites B (articles) | holds | holds |
| Cross-field rates are about a tenth or less of the within-field rates (articles) | holds | holds |
| Per eligible pair the two cross-field rates are about equal (ratio 0.8-1.25, articles) | holds | holds |
| Social terms appear almost only in Cluster B (each B rate at least 10 times the A rate) | holds | holds |
| EEG used about equally (rates within 25%) | holds | holds |
| fNIRS almost only in B; intracranial mostly in A | holds | holds |
| Cognitive terms more frequent in Cluster A | holds | holds |
| Aperiodic, surrogate and lagged-coherence tests each named in under 2% of papers in each cluster | holds | holds |
| At least 18 coupling labels in use in Cluster B, at least eight outside the query | holds | holds |
| The two top-ten lists of foundational works share no entry | holds | holds |
| Lachaux et al. (1999) cited by papers in both clusters | holds | holds |
| Some institutions contribute to both literatures (Supp. Fig. S1) | holds | holds |

## Every result under both queries

| Result | Full query | Without generic terms |
|---|---|---|
| Corpus: total; A only; B only; boundary | 2199; 1208; 963; 28 | 1894; 1226; 658; 10 |
| Cluster A: 2010, 2024, 2025 | 14, 116, 174 | 14, 116, 179 |
| Cluster B: 2010, 2024, 2025 | 17, 127, 197 | 5, 93, 155 |
| Growth per year, fit 2010-2024, Cluster A (95% CI) | 13.2% (9.7-16.8); doubling 5.6 y | 13.3% (9.7-16.9); doubling 5.6 y |
| Growth per year, fit 2010-2024, Cluster B (95% CI) | 18.1% (15.6-20.7); doubling 4.2 y | 26.9% (21.8-32.3); doubling 2.9 y |
| Growth per year, fit 2010-2024, whole corpus (95% CI) | 15.1% (13.3-16.9); doubling 4.9 y | 16.6% (13.9-19.4); doubling 4.5 y |
| Growth per year, fit 2010-2025, A / B / total | 13.4% / 18.8% / 15.6% | 13.5% / 27.2% / 17.0% |
| Mean papers per year 2010-2012 vs 2022-2024, A / B | 27.3 vs 116.7 / 14.3 vs 109.7 | 27.3 vs 118.0 / 5.3 vs 81.3 |
| Years in which B outnumbers A | 2010, 2023, 2024, 2025 |  |
| Corpus 2024 to 2025 | 54.9% | 60.0% |
| Boundary papers from 2019 on; in 2025 | 23 of 28; 7 | 10 of 10; 2 |
| Raw B to A : A to B, citing articles | 168:116 (1.45:1) | 85:43 (1.98:1) |
| Raw B to A : A to B, all citing papers | 176:133 (1.32:1) | 92:49 (1.88:1) |
| Raw B to A : A to B, citing reviews | 8:17 (0.47:1) | 7:6 (1.17:1) |
| Within A / within B, citing articles | 1770 / 4673 | 1831 / 4065 |
| Rate per 1,000 eligible pairs, B to A / A to B, articles | 0.246 / 0.229 (ratio 1.07) | 0.167 / 0.134 (ratio 1.25) |
| Rate per 1,000 eligible pairs, B to A / A to B, all papers | 0.243 / 0.245 (ratio 0.99) | 0.171 / 0.142 (ratio 1.2) |
| Rate per 1,000 eligible pairs, within A / within B, articles | 2.376 / 9.622 | 2.387 / 17.636 |
| Sensitivity: without B papers naming no modality as a word (articles; raw, rate ratio) | 41 dropped; 161:113; 1.05 | 19 dropped; 84:43; 1.22 |
| Sensitivity: title-qualifying excluded records added (articles; raw, rate ratio) | 184 added; 238:128; 1.35 | 177 added; 123:45; 1.72 |
| Words in titles and abstracts, A / B | 309899 / 243954 | 314146 / 159489 |
| Term: social interaction (per 10,000 words; papers) | A 1.19 (13, 1.1%); B 18.12 (243, 25.2%) | A 1.18 (13, 1.1%); B 26.08 (229, 34.8%) |
| Term: joint action (per 10,000 words; papers) | A 0.0 (0, 0.0%); B 3.89 (36, 3.7%) | A 0.0 (0, 0.0%); B 5.96 (36, 5.5%) |
| Term: cooperation (per 10,000 words; papers) | A 0.23 (6, 0.5%); B 20.66 (150, 15.6%) | A 0.22 (6, 0.5%); B 30.6 (144, 21.9%) |
| Term: second-person neuroscience (per 10,000 words; papers) | A 0.0 (0, 0.0%); B 0.29 (6, 0.6%) | A 0.0 (0, 0.0%); B 0.44 (6, 0.9%) |
| Term: mother-infant (per 10,000 words; papers) | A 0.03 (1, 0.1%); B 7.79 (58, 6.0%) | A 0.03 (1, 0.1%); B 10.41 (53, 8.1%) |
| Term: EEG (per 10,000 words; papers) | A 52.79 (584, 48.3%); B 54.19 (478, 49.6%) | A 52.94 (593, 48.4%); B 53.23 (319, 48.5%) |
| Term: MEG (per 10,000 words; papers) | A 7.94 (120, 9.9%); B 6.23 (52, 5.4%) | A 8.05 (123, 10.0%); B 6.33 (25, 3.8%) |
| Term: fNIRS (per 10,000 words; papers) | A 0.42 (6, 0.5%); B 37.59 (329, 34.2%) | A 0.41 (6, 0.5%); B 52.29 (295, 44.8%) |
| Term: fMRI (per 10,000 words; papers) | A 3.13 (39, 3.2%); B 14.47 (163, 16.9%) | A 3.53 (40, 3.3%); B 10.66 (77, 11.7%) |
| Term: ECoG or iEEG (per 10,000 words; papers) | A 7.65 (107, 8.9%); B 0.57 (9, 0.9%) | A 7.58 (108, 8.8%); B 0.38 (3, 0.5%) |
| Term: attention (per 10,000 words; papers) | A 25.78 (291, 24.1%); B 11.19 (128, 13.3%) | A 25.69 (293, 23.9%); B 11.47 (86, 13.1%) |
| Term: memory (per 10,000 words; papers) | A 32.37 (308, 25.5%); B 4.88 (49, 5.1%) | A 32.21 (310, 25.3%); B 2.88 (22, 3.3%) |
| Term: perception (per 10,000 words; papers) | A 18.39 (241, 20.0%); B 5.94 (67, 7.0%) | A 18.34 (244, 19.9%); B 2.76 (23, 3.5%) |
| Term: prediction (per 10,000 words; papers) | A 8.62 (135, 11.2%); B 3.85 (48, 5.0%) | A 8.53 (136, 11.1%); B 3.2 (30, 4.6%) |
| Term: aperiodic or 1/f (per 10,000 words; papers) | A 1.39 (14, 1.2%); B 0.2 (2, 0.2%) | A 1.37 (14, 1.1%); B 0.19 (1, 0.2%) |
| Term: surrogate or shuffled (per 10,000 words; papers) | A 0.68 (13, 1.1%); B 0.78 (14, 1.5%) | A 0.67 (13, 1.1%); B 1.07 (13, 2.0%) |
| Term: lagged coherence (per 10,000 words; papers) | A 0.03 (1, 0.1%); B 0.0 (0, 0.0%) | A 0.03 (1, 0.1%); B 0.0 (0, 0.0%) |
| Term: burst (per 10,000 words; papers) | A 3.49 (44, 3.6%); B 0.25 (5, 0.5%) | A 3.44 (44, 3.6%); B 0.06 (1, 0.2%) |
| Coupling labels in use in B; of them outside the query | 18; 8 | 18; 10 (the two generic labels now count as outside the query) |
| B papers with 0 / 1 / 2 or more labels | 235 / 535 / 193 (20.0%) | 233 / 275 / 150 (22.8%) |
| Distinct labels in use: 2010, 2016, 2017, 2021, 2024, 2025 | 5, 10, 16, 16, 17, 13 | 4, 8, 16, 14, 16, 13 |
| Most used labels in B (papers): neural synchronisation; inter-brain synchrony; neural coupling | 265; 132; 95 | 41; 132; 28 |
| Distinct cited works outside the corpus | 63247 | 54852 |
| Shared entries between the two top-ten lists | 0 | 0 |
| Top ten cited by Cluster A (citing papers) | Delorme 2004 (196); Canolty 2006 (187); Canolty 2010 (185); Tort 2010 (161); Oostenveld 2010 (144); Fries 2005 (128); Buzsáki 2004 (128); Lakatos 2008 (104); Maris 2007 (98); Schroeder 2008 (98) | Delorme 2004 (199); Canolty 2010 (189); Canolty 2006 (189); Tort 2010 (162); Oostenveld 2010 (148); Fries 2005 (130); Buzsáki 2004 (129); Lakatos 2008 (106); Maris 2007 (100); Schroeder 2008 (100) |
| Top ten cited by Cluster B (citing papers) | Cui 2011 (236); Montague 2002 (188); Jiang 2012 (144); Grinsted 2004 (140); Babiloni 2012 (136); Hasson 2012 (133); Reindl 2018 (124); Redcay 2019 (110); Lindenberger 2009 (108); Schilbach 2013 (104) | Cui 2011 (218); Montague 2002 (181); Babiloni 2012 (132); Jiang 2012 (126); Grinsted 2004 (123); Hasson 2012 (121); Reindl 2018 (116); Lindenberger 2009 (107); Schilbach 2013 (97); Redcay 2019 (95) |
| Lachaux et al. 1999, citing A / B papers | 62 / 75 | 64 / 52 |
| Institutions: distinct; only A; only B; both; boundary only | 2098; 899; 660; 521; 18 | 1858; 1057; 415; 382; 4 |
| Supp. Fig. S1: plotted (both clusters, credit >= 2); numbered (credit >= 10) | 188; 14 | 154; 9 |
| Largest contributor to A | University of Cambridge (A 11.1, B 3.02) | University of Cambridge (A 11.1, B 2.32) |
| Largest contributor to B | East China Normal University (A 1.25, B 30.16) | East China Normal University (A 1.25, B 26.74) |
| Most balanced of the numbered institutions | University College London (A 9.87, B 10.34); Max Planck Institute for Human Cognitive and Brain Sciences (A 4.95, B 5.5) | University College London (A 9.87, B 8.54); Yale University (A 3.33, B 8.03) |
| Top 15 contributors to A by country | US 4, GB 2, FR 2, NL 2, CA 2, JP 1, CN 1, DE 1 | GB 3, US 3, FR 2, NL 2, CA 2, JP 1, CN 1, DE 1 |
| Top 15 contributors to B by country | CN 6, IT 3, US 3, GB 1, IL 1, SG 1 | CN 6, US 3, IT 2, GB 1, IL 1, SG 1, RU 1 |
| Papers without institution records (A, B) | 133, 65 | 133, 48 |
| Precision from the audit sample (inter-brain share, Wilson 95% CI) | 72 of 100: 72% (63-80%) | 68 of 73: 93% (85-97%) |

Numbered institutions (Supp. Fig. S1), without generic terms: East China Normal University (A 1.25, B 26.74); Università Cattolica del Sacro Cuore (A 3.14, B 21.89); University College London (A 9.87, B 8.54); University of Cambridge (A 11.1, B 2.32); University of Milan (A 2.83, B 9.2); Beijing Normal University (A 3.1, B 8.82); Yale University (A 3.33, B 8.03); Centre National de la Recherche Scientifique (A 9.55, B 1.76); University of North Carolina at Chapel Hill (A 9.9, B 1.11).

## Notes

- The per-pair cross-field rate ratio (articles) moves from 1.07 to 1.25, the upper limit of the "about equal" band; the raw imbalance grows from 1.45:1 to 1.98:1. Both cross-field rates fall (0.246 to 0.167 and 0.229 to 0.134 per 1,000 pairs) while the within-B rate rises (9.622 to 17.636), so the two fields cite each other even more rarely relative to themselves.
- The sensitivity row of Supp. Table S1 that removes the 305 papers (rate ratio 1.31) keeps the 18 boundary papers as boundary papers; under the stricter query those 18 satisfy only the Cluster A rule and count as Cluster A, which gives the values here.
- Under the stricter query Cluster B is smaller than Cluster A in every year, so the statement that Cluster B outnumbers Cluster A from 2023 is specific to the full query. Growth: Cluster B grows faster under both queries.
- Surrogate, shuffled or pseudo-pair tests: 13 of 658 Cluster B papers under the stricter query, just under 2%.
- Years in the two top-ten rows are OpenAlex publication years. Supplementary Table S1 gives the year of the journal volume: Cui et al., 2012; Babiloni & Astolfi, 2014; Oostenveld et al., 2011; Schroeder & Lakatos, 2009.
