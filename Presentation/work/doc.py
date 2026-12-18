from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import json
from pathlib import Path
notes=json.load(open("notes.json",encoding="utf8"))
viva=[
("What does HELIOS predict?","For one active solar region, we predict whether at least one M- or X-class flare will begin in the next 24 hours. We use the preceding 12 hours and issue a binary alert. We do not predict the exact time, location or flare magnitude."),
("What does one row represent?","A model row summarizes one observation window. The SWAN-SF archive contains 331,185 windows for 3,205 tracked regions from 2010 to 2018. Each window has 60 time slots at 12-minute intervals. One HARP identifier tracks one magnetic patch on the Sun."),
("Why do 6,234 positive windows represent only 431 major events?","Overlapping forecasts can all include the same flare. We count windows when evaluating predictions and distinct catalog events when describing physical eruptions. The archive-wide positive share is 6,234 divided by 331,185, or 1.88%."),
("How did you handle missing and unreliable readings?","The archive’s IS_TMFI flag tells us which samples to trust. We masked untrusted measurements, calculated summaries from valid samples and fitted median imputation on training data. Step features only compare adjacent valid slots. We also tested mean, median and KNN imputation with controlled 10% masking."),
("Why use chronological partitions?","A random split could put overlapping windows from one region into both training and testing. We mined partition 1, trained classifiers on 2 and 3, chose models and thresholds on 4 and tested on 5. We removed 3,181 boundary windows. All ten partition pairs passed checks for shared regions, events and time overlap."),
("How did you handle class imbalance?","We compared unweighted fitting, class weighting and undersampling. We preserved the natural class proportions for validation and testing. A rule that always predicts no major flare would miss every positive window despite high accuracy. That is why we report precision, recall and average precision."),
("How did 292 inputs become 12?","The all-input comparison used 292 varying candidates. We screened for redundancy and ran sequential forward selection on a pool of up to 24. SFS adds one feature at a time. The final set covers eight magnetic parameters, including a flux proxy near polarity boundaries and changes in vertical current density."),
("Why choose SFS over particle swarm search?","SFS scored 0.4263 against 0.4252 for particle swarm. The score averages two models’ average precision on partition 3 after training on partition 2. The gap was tiny. We treated it as a selection result and reserved partition 4 for classifier comparison."),
("How do clustering and classification differ?","K-Means grouped windows by magnetic similarity without flare labels. We checked labels afterward and found 93 positives among 641 Group 1 windows, or 14.5%. All 6,527 discovery windows had a 2.5% rate. Classification instead learns from known outcomes to score new windows."),
("Did K-Means use just the two axes shown on the slide?","No. We used 72 summaries across 24 magnetic parameters and projected them onto 20 principal components. The map displays two components for 3,500 sampled windows. Rates come from the full discovery sample. We also compared Ward hierarchical clustering, DBSCAN and HDBSCAN."),
("How did you check unusual magnetic behavior?","Isolation Forest and Local Outlier Factor scored unusual windows. Above the discovery 95th percentile of Isolation Forest scores, 14.0% of 4,830 validation windows preceded major flares, versus 0.87% in the remaining 45,902. An unusual window alone does not establish that a flare will occur."),
("How do association rules differ from sequences?","Apriori and FP-Growth find conditions in the same window. For example, an extreme range of net current helicity magnitude and extreme peak flux proxy matched 1,650 validation windows, 645 positive. N-grams require adjacent states, while PrefixSpan can skip states. The two-block example matched 410 positives in 1,218 windows."),
("What are support, confidence and lift?","Support divides joint matches by all windows. Confidence divides joint matches by pattern matches. Lift divides confidence by the outcome’s baseline rate. The two-block sequence had 33.7% confidence versus 2.12% overall, about 15.9 times the baseline. Overlap and shared regions limit how independently we can count those matches."),
("Which classifier won, and why?","Unweighted logistic regression led the 14 configurations on partition 4 with 0.537 average precision. Its held-out average precision was 0.527. AP rewards placing positive windows near the top across thresholds. Precision measures the fraction of alerts that were correct at one threshold."),
("How do TSS and HSS change the alerts?","True Skill Statistic subtracts the false positive rate from recall. Heidke Skill Score measures agreement beyond chance. On test data, the validation TSS threshold caught 870 of 990 major windows with 4,015 false alerts. The HSS threshold caught 444 with 368 false alerts. The choice depends on the cost of a miss."),
("Does a model score of 0.446 mean a 44.6% chance?","We use the raw score to rank windows and compare it with a threshold. Probability estimates require a separate calibration step. HELIOS evaluated Platt calibration on validation data using region groups, then applied the fitted calibration to test scores. The forecast example uses the raw score."),
("Did the extra data mining features improve prediction?","We held XGBoost settings fixed. A used conventional features, B added patterns and C added regimes and anomaly scores. Test AP went from 0.511 to 0.502 to 0.525. The paired 95% interval for C minus A was −0.023 to +0.052, including zero. We resampled 758 region groups over 250 draws. HSS-threshold precision fell from 53.9% to 35.4% between A and C."),
("Is the dashboard predicting live solar activity?","It runs a frozen model on real historical inputs and compares the score with the stored result. The outcome stays hidden until the second reveal. A later solar cycle would give us a stronger test of generalization. Operational use would also require live data, monitoring and a decision about acceptable false alarms.")
]
N='0F1D36'; G='0F766E'; O='B7470B'; S='47596B'
def run(p,s,sz,b=False,color=N):
 r=p.add_run(s);r.font.name='Segoe UI';r.bold=b;r.font.size=Pt(sz);r.font.color.rgb=RGBColor.from_string(color);return r
def para(text,sz,b=False,color=N,before=0,after=0,role=None):
 p=doc.add_paragraph(style=role)
 f=p.paragraph_format;f.space_before=Pt(before);f.space_after=Pt(after);f.line_spacing=1.09
 run(p,text,sz,b,color);return p
for script in [True,False]:
 doc=Document()
 sec=doc.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69)
 sec.left_margin=sec.right_margin=Inches(.79);sec.top_margin=Inches(.94);sec.bottom_margin=Inches(.8)
 sec.header_distance=Inches(.32);sec.footer_distance=Inches(.36)
 h=sec.header.paragraphs[0];h.add_run().add_picture('logo.png',width=Inches(1.32))
 ft=sec.footer.paragraphs[0]
 run(ft,('HELIOS    /    Presentation script' if script else 'HELIOS    /    Viva preparation')+'                                  Data Mining      /      ',9,True,S)
 fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');ft._p.append(fld)
 for member in range(3):
  if member:doc.add_page_break()
  if script:
   part=notes[member*4:member*4+4];secs=sum(x[1] for x in part)
   para(f'PRESENTER {member+1}     /     SLIDES {member*4+1}–{member*4+4}     /     {secs//60} MIN {secs%60:02} SEC',10,True,O)
   para(['The research question','Discovering magnetic patterns','Forecasts and their limits'][member],23,True,N,3,6,'Heading 1')
   for i,(topic,t,body,source) in enumerate(part):
    p=para(f'{member*4+i+1:02}   {topic}',13.5,True,G,9,3,'Heading 2');run(p,f'    {t}s',10,True,O)
    para(body,11.2,False,N)
  else:
   para(f'VIVA PREPARATION     /     QUESTIONS {member*6+1}–{member*6+6}',10,True,O)
   para(['Data and study design','Mining magnetic behavior','Prediction and evaluation'][member],22,True,N,3,5,'Heading 1')
   for i,(q,a) in enumerate(viva[member*6:member*6+6]):
    para(f'{member*6+i+1:02}   {q}',12.5,True,G,10,3,'Heading 2')
    para(a,10.9,False,N)
   para(['Evidence    Dataset audit, temporal leakage report and verified partition counts','Evidence    Feature selection, magnetic regimes and association mining reports','Evidence    Model evaluation report, classification results and paired bootstrap intervals'][member],9,False,S,12)
 doc.core_properties.author='HELIOS';doc.core_properties.title='HELIOS presentation script' if script else 'HELIOS viva preparation'
 doc.save('script.docx' if script else 'viva.docx')

