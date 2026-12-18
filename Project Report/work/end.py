h(7,'Anomaly detection')
sh('7.1  What makes a window unusual?')
b('A window may be far from every cluster centre or sit in a sparse part of an otherwise dense group. We asked whether such windows deserve closer attention. Both detectors used the same 20-component representation fitted to the P1 discovery sample.')
b('Isolation Forest uses random splits to separate observations [8]. Windows that take few splits to isolate receive high anomaly scores. We fitted 150 trees using subsamples of 512 windows. Local Outlier Factor (LOF) compares the local density around each new point with the densities around its 25 neighbours [9].')
fig(9,'Major-flare rates on P4 for windows at or above each discovery cutoff compared with those below it.')
sh('7.2  Testing the cutoffs on later observations')
b('We set each cutoff at the 95th percentile of its P1 scores and kept it fixed. A cutoff that flags about 5% of discovery windows can flag a much larger share of later data. LOF flagged nearly a third of P4, which limits its usefulness for narrowing a review queue.')
table(4,'Positive windows divided by the number of windows in each P4 group.',[2.02,1.12,1.62,1.72],[
['Detector','Cutoff','At or above','Below cutoff'],['Isolation Forest','0.5069','678 / 4,830','398 / 45,902'],['Local Outlier Factor','1.2275','625 / 15,649','451 / 35,083']])
sh('7.3  Interpreting an anomaly')
b('Across all 50,732 validation windows the major-flare rate was 2.12%. At or above the Isolation Forest cutoff it rose to 14.04%. Even here, 4,152 flagged windows had no major flare. A high score tells us that a magnetic state is uncommon. It cannot confirm that a flare will follow.')
h(8,'Association rules and sequential patterns')
sh('8.1  Which conditions occur together?')
b('We grouped values by P1 percentiles and required at least 0.2% support for itemsets and 5% confidence for rules. Apriori prunes candidates using their subsets [10]. FP-Growth mines a tree of shared items [11]. Each found 517 frequent itemsets and 256 rules, including 11 with a major flare as the outcome.')
b('One rule combines an unusually large range in the magnitude of net current helicity with a high peak in magnetic flux near strong polarity boundaries. Both summaries reached the extreme category, set at the discovery 95th percentile. Of 1,650 matching validation windows across 31 patches, 645 preceded a major flare.')
table(5,'Three ways of reading the same association on P4.',[1.22,2.05,3.21],[
['Measure','Calculation','Meaning'],['Support','645 / 50,732 = 1.27%','Share with both conditions and the outcome.'],['Confidence','645 / 1,650 = 39.09%','Major-flare rate among matches.'],['Lift','0.39091 / 0.02121 ≈ 18.43','Ratio to the full validation rate.']],10)
sh('8.2  Does the order matter?')
b('We divided each window into four three-hour blocks. N-grams require consecutive blocks, while PrefixSpan permits gaps [12]. We looked for two adjacent blocks where both total unsigned current helicity and mean shear had medians at or above their P1 93rd percentiles.')
fig(10,'The adjacent pair and the whole-window rule compared with the P4 baseline.',6.0)
b('The pair matched 1,218 windows from only 16 patches. Of these, 410 preceded a major flare (33.66%, lift 15.87). The small number of patches limits generalisation. Association alone cannot establish causation.')
h(9,'Classification and flare prediction')
sh('9.1  Selecting a classifier')
b('We compared linear discriminant analysis (LDA), logistic regression, trees, ensembles, support vector machines and nearest neighbours. The refit pool combined 129,280 P2 and P3 windows, including 2,590 positives. We compared class weights, a 1:4 ratio of positives to negatives after undersampling and the original class balance. The nearest-neighbour and support vector models used a smaller sample of 16,096 windows grouped by patch.')
fig(11,'Validation AP for 14 configurations. Section 12 compares XGBoost variants A, B and C.',5.25)
b('Unweighted logistic regression ranked first with AP 0.5369. It combined the 12 selected inputs using fitted coefficients with regularisation strength controlled by C = 0.25. We set both alert thresholds on P4.')
sh('9.2  A forecast for patch 7115')
fig(12,'The raw score exceeded the sensitive cutoff and triggered an alert.')
b('The minimum flux proxy added 9.45 to the log odds. The peak vertical-field gradient and the largest step in the flux proxy reduced them by 1.70 and 1.19. Including all terms gave a raw score of 0.446. Alerts use this score. A separate sigmoid fitted on P4 estimates probabilities.')
h(10,'Performance on the held-out test set')
sh('10.1  How well did the model rank windows?')
b('P5 contained 990 positive windows among 75,365 (1.31%). With the ranking fixed, logistic regression achieved AP 0.5268. Always predicting the negative class would yield 98.69% accuracy on this partition and miss every positive. We therefore examined the actual decisions at both thresholds.')
fig(13,'Test decisions from the same scores. The left column shows alerts and the right shows no alerts.')
sh('10.2  Two ways to set an alert')
b('We chose one cutoff to maximise the True Skill Statistic (TSS), the detection rate minus the false-positive rate. The other maximised the Heidke Skill Score (HSS), which measures agreement beyond chance. Both choices used P4. We carried them into P5 unchanged.')
table(6,'Test results at the two validation cutoffs. Both cutoffs use the same ranking.',[1.17,1.07,1.04,.91,.76,.76,.77],[
['Criterion','Cutoff','Precision','Recall','F1','TSS','HSS'],['Max TSS','0.04520','17.81%','87.88%','0.296','0.825','0.280'],['Max HSS','0.23932','54.68%','44.85%','0.493','0.444','0.487']])
b('Precision is the fraction of alerts followed by a major flare. Recall is the fraction of positive windows detected. F1 combines the two through their harmonic mean. AP summarises precision across recall levels, so it can differ substantially from the precision at either cutoff.')
sh('10.3  What does the stricter cutoff cost?')
b('Raising the cutoff reduced false alarms from 4,015 to 368, avoiding 3,647 unnecessary alerts. It also reduced detections from 870 to 444. The stricter setting missed 426 additional positive windows. These counts measure window decisions, and repeated alerts can refer to one event.')
h(11,'The HELIOS dashboard')
b('We built seven pages in Python with Streamlit and Plotly. The dashboard caches local tables and Parquet data so users can change views without repeating the experiments.')
fig(14,'Mission Control introduces the archive and provides a starting point for the investigation.',4.8)
b('Data Observatory shows activity over time. Feature Intelligence compares input selection methods. Magnetic Regime Explorer shows clusters and anomalies, while Pattern Discovery lets readers check how often a rule or sequence appears before a major flare.')
fig(15,'Flare Prediction shows the magnetic trace for a selected historical window before revealing its outcome.',4.8)
b('In Flare Prediction, choose a case and inspect the trace. Reveal runs the saved classifier on that window and checks its score against the stored result before showing the archived outcome. Changing the case resets the reveal. Research Findings brings the comparisons together. All forecasts use historical observations.')
h(12,'Findings, discussion and limitations')
sh('12.1  What did the magnetic data reveal?')
b('A compact model gave the strongest ranking. The 12 selected inputs preserved information about both field strength and change over time. A simple linear combination of those summaries led the P4 comparison, despite the flexibility of the tree ensembles.')
b('Magnetic conditions also helped us identify windows worth reviewing. In P1, one cluster contained 93 of 164 positives. In P4, the joint rule had a high conditional rate but covered only 31 patches. A pattern can describe a small group well and still contribute little to the ranking of all windows.')
sh('12.2  Did the extra information improve predictions?')
b('We held the tuned XGBoost settings constant and changed the inputs. Model A used the 12 selected features. B added 14 rule and sequence indicators. C used 33 inputs in total, including cluster membership, the relative distance gap between the two nearest centres and both anomaly scores. Each model had its own validation cutoff.')
fig(16,'Held-out comparison of three XGBoost input sets. Precision uses each model’s HSS cutoff.')
b('Adding patterns alone lowered AP. The full set raised AP by 0.014 over A, but HSS-cutoff precision fell by 18.53 percentage points. At the TSS cutoff, precision changed little, from 16.47% to 16.58%. The loss of precision therefore depends on the decision rule.')
b('We resampled the same 758 test patches for each model in 250 paired bootstrap draws. The 95% interval for the AP difference between C and A ran from −0.023 to +0.052. It includes zero, so we cannot conclude that the extra features improved ranking.')
sh('12.3  What the benchmark leaves open')
b('Overlapping windows within a patch share measurements. They give us fewer independent examples than the row count suggests. The archive ends in 2018, and the proportion of positives changes over time. A later solar cycle could change both the model ranking and the number of false alarms.')
h(13,'Conclusion and future work')
sh('13.1  Answer to the research question')
b('Twelve hours of magnetic history helped us rank the risk of a major flare in the next day. The best validation model reached 0.527 AP on unseen test regions. Persistent helicity and shear identified a particularly active subset, but adding pattern indicators did not reliably improve the classifier.')
sh('13.2  Further evaluation')
b('We would next test the frozen model on a later solar cycle, count distinct events caught and group repeat alerts from the same region. We would also check calibration again and choose a threshold using an explicit cost for each missed event and false warning before considering operational use.')
h(0,'References').paragraph_format.space_before=Pt(8)
refs=[
('NOAA Space Weather Prediction Center','Solar flares (radio blackouts)','Accessed Dec. 18, 2026.','https://www.spaceweather.gov/phenomena/solar-flares-radio-blackouts'),
('NASA','The Heliopedia','Accessed Dec. 18, 2026.','https://science.nasa.gov/reference/the-heliopedia/'),
('R. A. Angryk et al.','SWAN-SF','Harvard Dataverse, ver. 1, 2020.','10.7910/DVN/EBCFKM'),
('R. A. Angryk et al.','Multivariate time series dataset for space weather data analytics','Scientific Data, vol. 7, art. 227, 2020.','10.1038/s41597-020-0548-x'),
('M. G. Bobra et al.','The Helioseismic and Magnetic Imager (HMI) vector magnetic field pipeline: SHARPs – Space-Weather HMI Active Region Patches','Solar Physics, vol. 289, pp. 3549–3578, 2014.','10.1007/s11207-014-0529-3'),
('A. Ahmadzadeh et al.','How to train your flare prediction model: Revisiting robust sampling of rare events','Astrophys. J. Suppl. Ser., vol. 254, art. 23, 2021.','10.3847/1538-4365/abec88'),
('T. Saito and M. Rehmsmeier','The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets','PLOS ONE, vol. 10, no. 3, e0118432, 2015.','10.1371/journal.pone.0118432'),
('F. T. Liu, K. M. Ting and Z.-H. Zhou','Isolation Forest','Proc. IEEE ICDM, pp. 413–422, 2008.','10.1109/ICDM.2008.17'),
('M. M. Breunig et al.','LOF: Identifying density-based local outliers','Proc. ACM SIGMOD, pp. 93–104, 2000.','10.1145/342893.342388'),
('R. Agrawal and R. Srikant','Fast algorithms for mining association rules','Proc. VLDB, pp. 487–499, 1994.','https://www.vldb.org/conf/1994/P487.PDF'),
('J. Han, J. Pei and Y. Yin','Mining frequent patterns without candidate generation','Proc. ACM SIGMOD, pp. 1–12, 2000.','10.1145/342009.335372'),
('J. Pei et al.','PrefixSpan: Mining sequential patterns efficiently by prefix-projected pattern growth','Proc. IEEE ICDE, pp. 215–224, 2001.','10.1109/ICDE.2001.914830')]
for i,(auth,name,pub,url) in enumerate(refs,1):
 p=d.add_paragraph();f=space(p,0,5,1.08);f.left_indent=Pt(23);f.first_line_indent=Pt(-23);f.tab_stops.add_tab_stop(Pt(23))
 fmt(p.add_run(f'[{i}]\t'),10,nav,True);fmt(p.add_run(auth+', “'),10)
 if url.startswith('https'):
  link(p,name,url);fmt(p.add_run(',” '+pub),10)
 else:
  fmt(p.add_run(name+',” '+pub+' '),10);link(p,'doi:'+url,'https://doi.org/'+url)
Path('refs.json').write_text(json.dumps(refs,ensure_ascii=False),encoding='utf-8')
