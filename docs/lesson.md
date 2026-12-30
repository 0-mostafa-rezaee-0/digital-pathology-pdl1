# Lesson: three scores from one slide, and how many cells you must count

This lesson explains how pathologists score a protein called PD-L1, why two official scores can give opposite answers for the same tumour, and why counting a hundred cells is often not enough. It stands alone: you need no code and no pictures. All results come from real, public tissue images unless a sentence says otherwise.

## 1. The problem

### A brake on the immune system

T cells are immune cells that can kill cancer cells. They carry a receptor, a kind of switch on their surface, called PD-1. When PD-1 is touched by a matching protein called PD-L1, the T cell slows down. Healthy tissue uses this brake to avoid being attacked by its own immune system. Some tumours use it to hide.

Drugs called checkpoint inhibitors block this contact and release the brake. Pembrolizumab, sold as Keytruda, is one of them. These drugs help some patients a great deal and others not at all, so doctors look for a biomarker: something they can measure beforehand that hints at who will benefit. PD-L1 on the tumour is the most widely used one.

The stakes are real. In a trial called KEYNOTE-024, 305 people with advanced lung cancer were chosen because at least half of their tumour cells carried PD-L1. Those who got pembrolizumab went a median of 10.3 months before the cancer grew. With chemotherapy it was 6.0 months. A percentage read by eye under a microscope decided who could join.

### How PD-L1 becomes visible

A thin slice of tumour is treated with an antibody, a protein that sticks only to PD-L1. A chemical step then leaves a brown colour wherever the antibody stuck. A second, blue dye colours every nucleus, so all cells can be seen. This method is called immunohistochemistry, or IHC. A cell with PD-L1 looks like a blue dot with a brown ring, because PD-L1 sits in the cell's outer membrane.

The picture must now become a number. This is where it gets interesting, because there is more than one way to do it.

## 2. The idea: three ways to make a number

### TPS, the tumour proportion score

TPS asks: of all living tumour cells, what percentage carries PD-L1?

TPS = stained tumour cells / all living tumour cells x 100

A tumour cell counts as stained if any part of its membrane is stained, at any strength. Immune cells are ignored even when they are dark brown. In lung cancer the common cut-offs are 1% and 50%.

### CPS, the combined positive score

CPS asks: how many PD-L1 carrying cells of any relevant kind are there for every 100 tumour cells?

CPS = (stained tumour cells + stained lymphocytes + stained macrophages) / all living tumour cells x 100

Lymphocytes and macrophages are immune cells. They are added above the line but not below it. So CPS is not a percentage. If there are 100 tumour cells and 130 stained cells, the sum gives 130, and the rules cap it at 100. Other immune cells, such as plasma cells and neutrophils, do not count. Only immune cells inside or next to the tumour count. Common cut-offs are 1 and 10.

### IC, the immune cell score of the SP142 test

SP142 is the name of another antibody with its own rules. Its IC score asks: what share of the tumour area is covered by stained immune cells? It measures area, not number of cells. In lung cancer that test is positive when 50% of tumour cells are stained or when immune cells cover 10% of the tumour area.

### A worked example by hand

Imagine a small region with:

- 200 living tumour cells, 3 of them stained
- 97 lymphocytes and macrophages, 17 of them stained
- 60 other cells, such as cells of blood vessels

Step 1, TPS: 3 divided by 200 is 0.015. Times 100, TPS is 1.5%.

Step 2, CPS: 3 plus 17 is 20 stained cells. 20 divided by 200 is 0.1. Times 100, CPS is 10.

Step 3, what did not matter: the 80 unstained immune cells and the 60 other cells changed nothing.

Step 4, compare with cut-offs: TPS passes 1% but not 50%. CPS passes 1 and exactly reaches 10, and a score equal to the cut-off counts as positive.

Now change one fact. Suppose the 3 stained tumour cells were really immune cells lying on top of the tumour. TPS becomes 0 out of 197, so it drops from positive to negative. CPS becomes 20 out of 197, or 10.2, and stays positive. One mistaken identity, repeated three times, flips one score and leaves the other alone.

### A real field where the scores disagree

We used six microscope fields from a public dataset called Pan-Multiplex. In these images each protein has its own fluorescent colour, so tumour cells, immune cells and PD-L1 can be told apart far better than with brown stain. Experts checked the call for every cell.

In one field of bowel tissue there were 5,572 tumour cells. 45 of them were stained, so TPS was 0.8%. Between the tumour nests lay 332 stained immune cells. So CPS was 45 plus 332, divided by 5,572, times 100: 6.8. If TPS 1% is the rule, this field is negative. If CPS 1 is the rule, it is clearly positive. Nothing about the tissue changed. Only the question did.

This field also shows how thin a verdict can be. Its 95% interval for TPS (section 3 explains the term) runs from 0.6 to 1.1%, so 1% is not ruled out. The experts were unsure about 41 more tumour cells. Count those as stained and TPS becomes 1.5%, which is positive.

A second bowel field is a cleaner example. TPS was 0.02%, one stained tumour cell among 6,396, and CPS was 2.8. Counting every unsure cell as stained moves TPS only to 0.09%. Negative by one score, positive by the other, either way.

One caution. In these images tumour cells were recognised by keratin, a protein of surface tissue. Normal gland cells have keratin too, so some of the "tumour" cells may be healthy.

## 3. How many cells are enough?

### The easy part: chance

The official manuals ask for at least 100 living tumour cells. Is that enough to say a tumour is below 1%?

Suppose you count 100 tumour cells and none is stained. Your best guess is 0%. But could the real value be 2%, and you were unlucky? Yes, easily. A confidence interval puts limits on this. It is a range built so that, over many repeats, 95 out of 100 such ranges contain the real value. For 0 stained out of 100, the 95% interval runs from 0 to 3.7%. The cut-off of 1% is still inside. You need about 381 cells with none stained before the interval ends at 1%.

The closer the truth lies to the cut-off, the harder it gets. If the real TPS is 3%, you need about 430 cells to have a 9 in 10 chance of an interval clear of 1%. If it is 2%, about 1,350. If it is 40% and the cut-off is 50%, about 260. At 45%, about 1,050. If the real value sits exactly on the cut-off, no number of cells will ever settle it.

### The hard part: neighbours are alike

All of that assumes each counted cell is a fresh, independent draw, like tossing a coin. Tissue does not work like that. Stained tumour cells come in patches. If you look at one spot and count the 100 nearest tumour cells, you mostly learn about that spot.

Statisticians express this with the design effect. It says how many times larger the error is, in squared terms, than it would be with independent cells. With a design effect of 10, counting 100 neighbouring cells is worth counting 10 independent ones.

We measured it on real lung cancers from a public dataset called IGNITE, where several hundred thousand cells have been labelled. For each region we knew the TPS of the whole region. Then a computer counted only 100 tumour cells, in three ways, 4,000 times each:

- Scattered: 100 tumour cells picked at random from the whole region.
- One spot: the 100 tumour cells nearest to one random tumour cell.
- Five spots: 20 tumour cells at each of five places.

Then we asked how often the 95% interval really contained the region's TPS. We looked at 31 regions, from 14 patients, with a mixed pattern: a TPS between 5% and 95%, so there is something to miss.

- Scattered: 96% of the time. The promise was kept.
- One spot: 26% of the time.
- Five spots: 42% of the time.

The median design effect for one spot was about 18. So 100 neighbouring cells carried as much information as roughly five or six independent ones.

In tumours that are almost all stained or almost all unstained, one spot is far less misleading. Over all 71 regions that held both stained and unstained cells, the interval from one spot held the truth 59% of the time. That is still a long way from 95%.

Counting more cells in the same spot did not repair this. Eight regions, from 4 patients, were large enough to count 400 cells. In those, the interval from one spot held the truth 44% of the time with 50 cells, 17% with 100, 17% with 200 and 14% with 400. The interval gets narrower with every cell, because the formula believes each cell is news, but the count stays stuck in its neighbourhood. You become more certain, not more right.

Imagine a line chart of those eight regions. Across the bottom is the number of cells counted: 50, 100, 200, 400. Upwards is how often the interval keeps its promise. The line for scattered counting is flat at the top, near 95%. The line for one spot falls from 44% to 17% and then stays low. The line for five spots runs from 60% down to 27%, between the two.

The practical lesson: spread out first, count more second. Look over the whole slide, and take cells from many places. This is why the manual tells pathologists to divide an uneven tumour into sections, score each and average.

### The same trap for CPS

For CPS there is a twist. Stained immune cells often sit in the tissue between tumour nests. If you start on a tumour nest and count the nearest 100 tumour cells, you may never reach them. In the second bowel field above, with a real CPS of 2.8, a count at one spot gave a CPS below 1, the wrong side, 60% of the time. Scattered counting got it wrong 6% of the time.

The error has a direction: one spot on a tumour nest tends to give a CPS that is too low. When the real CPS is below the cut-off, that looks like good counting. In another bowel field with a real CPS of 0.4, one spot gave the right side more often than scattered counting did, for the wrong reason.

## 4. People disagree too

In the IGNITE test set, six trained readers marked the cells in small regions of 21 patients. Each patient was read by three of them, separately. We computed each reader's TPS per patient. In 6 of 21 patients the readers did not all land in the same category (below 1%, 1 to 49%, 50% and above). Five of the six splits were at the 1% line. The median gap between the highest and lowest reader was about 8 percentage points, and the widest was 35.

These regions were small and chosen for research, so do not read this as the error rate of a clinic. Published work points the same way. In a study of 14 pathologists and 108 stomach or junction cancers, overall agreement on whether CPS was below 1 was only about 30%. That figure describes a large group of readers at once. Any two of them agree more often than that.

Low cut-offs are hard for a simple reason. At 1%, one or two cells decide.

## 5. What a computer can add

### A small detector

We trained a small neural network to find cells in brown-stain images and sort them into three groups: unstained tumour cell, stained tumour cell, and not a tumour cell. A neural network is a program that learns from examples. This one learned from 185 labelled regions of 44 patients. Its settings were chosen on 10 other patients. Then it was tested, once, on the 21 patients described above.

To judge it we use F1, a number from 0 to 1. It combines two questions: how many of the real cells did it find, and how many of its finds were real? People reading the same regions do not reach 1 against each other either, so the fair comparison is with them.

Averaged over the three groups, the results on the 21 patients were:

- One person against another: 0.69.
- Our small detector against the people: 0.61. Resampling the patients gives a 95% interval of 0.56 to 0.65.
- The larger model published by the makers of the dataset, against the same people: 0.60.

So the small model is about as good as the published one here, and clearly below a person. Its weak point is the group that matters most: for stained tumour cells it reaches 0.56, where people reach 0.70 with each other.

Finding a cell nucleus at all, without naming its kind, is much easier. There the detector scores 0.87 and people score 0.87 with each other.

What does this do to the final score? In 17 of 21 patients the detector's TPS fell in the same category as the middle reader's. Its TPS was typically 8 points away from that reader, and sometimes much more: in one patient it said 7.5% where the readers said 27, 41 and 44%. That is good enough to practise with and to talk about. It is not good enough to decide a treatment.

### Why software must be checked on every new slide batch

In the fluorescence fields we tried the simplest possible software: one brightness threshold per colour. We set it on two fields and used it on the third. In one field the experts' CPS was 6.8 and the borrowed threshold gave 39.7, because that image was brighter. In another it was 2.8 against 0.4, which crosses the cut-off of 1. The cells were the same. The threshold was not made for them.

## 6. Limits

- This is a teaching and research demo. It must not be used for a patient.
- The CPS results rest on six fields from two tissues. That is enough to show how scores can split, not to say how often they do.
- The six fields have no separate marker for macrophages, so their CPS is probably too low.
- Our IC score is a stand-in. We divide by the area of all outlined cells, not by the true tumour area.
- In the large IGNITE regions, cells were labelled in groups, which could make neighbours look more alike than they are. We checked this on the test regions, labelled cell by cell. With 20 cells counted, the clustering there was about as strong.
- "Real TPS" in the counting study means the TPS of a region, not of the patient's whole tumour.

## 7. Check yourself

1. A region has 400 living tumour cells, 2 stained, and 30 stained macrophages. What are TPS and CPS?
2. Can CPS be larger than 100? What is reported then?
3. You count 100 tumour cells and none is stained. May you say that TPS is below 1%?
4. A colleague counted 400 cells in one microscope field and reports a narrow interval. What should you ask?
5. Why does adding unstained lymphocytes to a slide not change CPS?

Answers:

1. TPS is 2 / 400 x 100 = 0.5%. CPS is (2 + 30) / 400 x 100 = 8.
2. The calculation can pass 100, because immune cells are counted above the line only. The report says 100.
3. Not with 95% confidence. The interval reaches 3.7%. About 381 cells with none stained are needed.
4. Whether the cells came from one spot. Neighbouring cells are alike, so the interval is likely too narrow. Ask for counts from several places.
5. Unstained immune cells are in neither the top nor the bottom of the fraction.

## Words to know

- Antibody: a protein that sticks to one particular target.
- Biomarker: something measured in the body that helps predict or guide.
- Confidence interval: a range built so that a stated share of such ranges, often 95%, holds the real value.
- Design effect: how much clustering inflates the squared error of a count.
- Lymphocyte: a family of immune cells that includes T cells.
- Macrophage: an immune cell that swallows debris and often carries PD-L1.
- Membrane: the outer skin of a cell.
- Stroma: the supporting tissue around tumour nests.
- Viable: alive, as opposed to dead or crushed.
