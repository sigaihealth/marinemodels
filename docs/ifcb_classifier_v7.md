# SIG.AI IFCB Classifier v7: model card and results

Version 7.0.0, 3 December 2026. [Model card on ocean.sig.ai](https://ocean.sig.ai/ifcb-classifier.html)

The SIG.AI IFCB Classifier identifies single Imaging FlowCytobot (IFCB) images. It names phytoplankton and microzooplankton at genus level where it can, and otherwise a higher group, detritus or an imaging artifact. Version 7 has 163 classes. Besides its five likeliest classes, it gives one answer: the most specific class or WoRMS group it is at least 70% sure of, so a cell it cannot tell apart from its relatives is named at the level it can, for example "centric diatom" rather than a guessed genus.

**Access.** Anyone can classify an image with the [hosted trial](https://ocean.sig.ai/ifcb-classifier.html#try), which runs on SIG.AI's server, and research agents can call the same service through the SIG.AI Ocean MCP server's `classify_ifcb` tool. SIG.AI keeps images people send to the trial, with their agreement ([data and privacy](https://ocean.sig.ai/data-and-privacy.html#uploads)). The weights are not public. Researchers can request the current model by email to [ocean@sig.ai](mailto:ocean@sig.ai). Please give your name, institution and intended use. Academic use is free with citation and credit to SIG.AI. Commercial use needs an agreement with SIG.AI. See the [license](../LICENSE) and [how to cite](../CITATION.cff).

Version 7 replaces version 5.1. It keeps 5.1's classes, training images, backbone and loss. One thing changed: some EcoTaxa exports draw a scale-bar strip under each image, and version 7 cuts that strip off before it looks at the cell, both in training and when it answers. It does better on collections it has not seen. See [Changes in version 7](#changes-in-version-7). Version 6 was an internal experiment and was not published. Version 5.1's card is [ifcb_classifier_v5.md](ifcb_classifier_v5.md).

## Summary

- **On new samples from its training collections, v7 is right 94.0% of the time.** That is 113,302 test images; top-5 accuracy is 99.6% and macro-F1 0.932. Version 5.1 scored 94.1% on the same images (difference −0.001, 95% interval −0.002 to +0.001).
- **On a collection it has not seen, expect about 84%.** Trained the same way with 8 collections held out, the model scored 0.843 on them (64,454 images), against 0.814 for version 5.1's recipe (+0.029, 95% interval +0.027 to +0.032). The gain comes from the three held-out collections whose images carry a strip. On the five without one it is level, and on one of the three (WOAC April 2025) it names cells less specifically than the experts did.
- **Group answers make wrong answers rarer.** At the 0.7 threshold, answers were wrong 2.3% of the time on the test images and 6.5% on the unseen collections (version 5.1: 2.3% and 7.0%). On the unseen collections the top class alone was wrong 9.5% of the time (version 5.1: 11.5%), counting any answer consistent with the label as right.
- **Scale-bar strips are cut off.** The service reports `scale_bar_strip_removed` with each answer. An image with a strip drawn under it gets the same frame, and so the same answer, as the image without it.

## Model

| | |
|---|---|
| Architecture | ConvNeXt-Tiny (torchvision), fine-tuned from ImageNet weights; 27.9 million parameters |
| Input | One grayscale IFCB region of interest. First, a scale-bar strip along the bottom edge, and the padding beside it, is cut off if there is one. The cell is then centered on a 192 × 192 canvas filled with the median gray of its border. A cell smaller than the canvas keeps its own pixel scale, since size tells many taxa apart; a larger one is scaled down to fit. |
| Strip rule | A strip is a band of at least 6 rows along the bottom edge, at most 40% of the image's height, that is almost wholly white (gray 245 or more) or black (16 or less) apart from a thin scale bar and its label. The rule is recorded in the release record and applied the same way in training and in the hosted service; on 4,000 training images, including 365 with a strip, the service's frames matched training's exactly. |
| Output | Probabilities over 163 classes. The hosted service averages them over the image's 8 flips and quarter turns, sums them up the WoRMS class tree, and gives as its answer the deepest class or group whose sum reaches 0.7. |
| Training | 980,031 images, at most 20,000 per class. 3 hours on one NVIDIA L40S, steps of 128 images, learning rate 1e-4. Augmentation: flips, quarter turns, magnification by up to ±15%, blur on 30% of images, gamma 0.8 to 1.25, noise, and contrast and brightness changes. Within each class, a collection with n images is drawn in proportion to √n. For an image labeled with a group class, such as "centric diatom, unidentified", half of its loss credits any class inside that group (13 of the 15 group classes; Chaetoceros and "green flagellate, unidentified" keep plain targets). The checkpoint with the best validation macro-F1 (0.928, step 139,851) was kept. |
| Files, on request | ONNX model (112 MB, opset 17, input normalization included; it matched PyTorch's top class on 4,096 of 4,096 check images); PyTorch checkpoint; class list; class tree; release record with the strip rule and SHA-256 checksums |
| Serving cost | 36 ms per image for one view and 285 ms for 8 views, on 2 CPU threads (measured for version 5.1, which has the same network) |

## Training data

The training, validation and test images are version 5.1's, from the same 108 IFCB collections; see [version 5.1's card](ifcb_classifier_v5.md#training-data) for how labels were matched to WoRMS, how duplicates were removed and how the splits were made. 980,031 images train, 142,309 validate and 113,302 test.

**Scale-bar strips.** 124,533 of the 1,235,642 selected images (10%) carry a strip, all from 16 EcoTaxa projects that draw one under every image, such as APERO, Tara Europa, RA2403 and RA2404, La Perouse May 2025, the Amundsen 2024 projects, WOAC April 2025 and CGFS 2023 stations. With the strip left on, a model can learn the strip as a sign of those projects' common classes, and an image with an unfamiliar strip looks unlike anything it has seen.

**Licenses.** Each collection keeps its own terms; the table at the end lists every collection. Check the source terms before any commercial use.

## Results

### Test: new samples from the training collections

| Images | Accuracy | Top-5 accuracy | Macro-F1 |
|---:|---:|---:|---:|
| 113,302 | **0.940** | 0.996 | 0.932 |

Test images are capped at 2,500 per class. So rare classes count far more than they would in a real sample, and accuracy on a real sample depends on which classes are common in it.

**By collection** (the 25 largest test sets). `ecotaxa-N` is EcoTaxa project N.

| Collection | Test images | Accuracy |
|---|---:|---:|
| ecotaxa-16503-ifcb-cgfs-2024-continuous | 10,431 | 0.892 |
| ecotaxa-12844-reference-ifcb-takuvik-arctic-subarctic-phytoplank | 7,438 | 0.946 |
| ecotaxa-14079-ifcb-seinemo-2-stations | 6,994 | 0.921 |
| ecotaxa-14387-ifcb-la-perouse-may-2024 | 6,457 | 0.965 |
| ecotaxa-10449-ifcb-la-perouse-may-2023 | 6,307 | 0.962 |
| daplankton | 5,205 | 0.996 |
| ecotaxa-22945-ifcb-carparc-continuous | 4,470 | 0.891 |
| ecotaxa-14388-ifcb-la-perouse-sept-2024 | 4,261 | 0.971 |
| ecotaxa-276-ifcb-naames01 | 3,973 | 0.930 |
| medplanktonset | 3,877 | 0.984 |
| syke-plankton_ifcb_2025 | 3,758 | 0.986 |
| ecotaxa-11915-ifcb-cgfs-2023-continuous | 3,582 | 0.941 |
| ecotaxa-12392-ifcb-apero | 3,576 | 0.987 |
| ecotaxa-1283-ifcb-exports-niskins | 2,918 | 0.905 |
| ecotaxa-373-ifcb-naames02-station-2 | 2,895 | 0.948 |
| ecotaxa-1277-ifcb-exports-cultures | 2,500 | 0.993 |
| ecotaxa-12257-ifcb-ibts24-stations | 2,199 | 0.931 |
| ecotaxa-502-ifcb-naames02-station-5 | 1,701 | 0.929 |
| ecotaxa-20092-ifcb-tara-europa-all-stations | 1,651 | 0.932 |
| ecotaxa-899-ifcb110-smhi-imaging-flow-cytometry-data-from-smhi | 1,505 | 0.992 |
| ecotaxa-16198-ra2403 | 1,436 | 0.858 |
| ecotaxa-11971-ifcb-ibts-2023-stations | 1,424 | 0.913 |
| ecotaxa-14990-ifcb-cgfs-2024-stations | 1,398 | 0.890 |
| ecotaxa-5635-ifcb-ut-2021-jerico-ri-gulf-of-finland-pilot-super | 1,392 | 0.986 |
| ecotaxa-16347-ra2404 | 1,270 | 0.899 |

**Most frequent confusions.** Most errors name the same organism more or less specifically, or swap classes that labs draw differently, such as detritus and artifacts.

| True class | Predicted | Images |
|---|---|---:|
| Phaeocystis | small flagellate | 359 |
| small flagellate | Phaeocystis | 262 |
| diatom, unidentified | Cerataulina | 163 |
| artefact or unclear | detritus | 118 |
| artefact or unclear | small unicells | 115 |
| Dinophyceae | Gymnodinium | 111 |
| detritus | artefact or unclear | 110 |
| pennate diatom, unidentified | Pseudo-nitzschia | 102 |
| centric diatom, unidentified | Thalassiosira | 96 |
| pennate diatom, unidentified | Navicula | 80 |
| artefact or unclear | Phaeocystis | 78 |
| artefact or unclear | small flagellate | 73 |

**Weakest classes.** Classes with very few test images have unreliable scores.

| Class | Test images | F1 |
|---|---:|---:|
| Raphidophyceae | 26 | 0.500 |
| Actinocyclus | 4 | 0.667 |
| Proterythropsis | 1 | 0.667 |
| Pseudochattonella | 4 | 0.667 |
| Amoeba | 16 | 0.706 |
| Meuniera | 54 | 0.719 |
| Laboea | 21 | 0.722 |
| artefact or unclear | 2,500 | 0.791 |
| Odontella | 33 | 0.794 |
| Choanoflagellatea | 6 | 0.800 |
| Katablepharis | 4 | 0.800 |
| Stenosemella | 5 | 0.800 |
| Phaeocystis | 2,500 | 0.801 |
| diatom, unidentified | 2,500 | 0.811 |
| Bacillaria | 14 | 0.815 |

**Against version 5.1, by class** (100 or more test images). Most classes moved by less than 2 points. The largest falls were Dactyliosolen (0.955 to 0.886), "green flagellate, unidentified" (0.938 to 0.897) and Warnowia (0.987 to 0.949); the largest gains were Bacterosira (0.885 to 0.927), Haptophyta (0.879 to 0.918) and Chrysotila (0.960 to 0.980).

### What to expect on a new collection

The release model trained on all 108 collections. To measure performance on a collection it has never seen, the same recipe was trained with 8 collections held out, along with every image from the same IFCB samples, and compared with version 5.1's recipe trained on the same data. Three of the eight carry a scale-bar strip on every image.

| Held-out collection | Images | Strip | Version 5.1 recipe | Version 7 recipe |
|---|---:|---|---:|---:|
| EXPORTS inline (STNP) | 4,952 | no | 0.940 | 0.936 |
| La Perouse May 2025 | 12,022 | yes | 0.771 | 0.937 |
| Tara Oceans Polar Circle, leg 06 (Ilulissat) | 10,212 | no | 0.896 | 0.893 |
| Tara Oceans Polar Circle, leg 01 (Lorient–Tromsø) | 7,431 | no | 0.864 | 0.865 |
| NAAMES 03 and 04 | 10,833 | no | 0.818 | 0.817 |
| CGFS 2023 stations | 8,717 | yes | 0.710 | 0.778 |
| PEACETIME | 3,677 | no | 0.745 | 0.745 |
| WOAC April 2025 | 6,610 | yes | 0.780 | 0.682 |
| **All eight** | **64,454** | | **0.814** | **0.843** |

Top-5 accuracy on these collections was 0.959 and macro-F1 0.686 (version 5.1's recipe: 0.945 and 0.636).

**Where the gain comes from.** On La Perouse May 2025 the top class matched the expert 16.6 points more often (95% interval +15.9 to +17.3), and on CGFS 2023 stations 6.8 points more (+6.0 to +7.5). With the strip left on, version 5.1's recipe called many La Perouse Haslea cells and detritus "bubble", and many CGFS Cryptophyceae Chaetoceros or detritus. A control run, version 5.1's model with the strip cut off only at answer time, scored 0.840, close to version 7's 0.843: most of the gain comes from cutting the strip, not from retraining.

**WOAC April 2025.** Here version 7's top class matched the expert less often (0.780 to 0.682), but it was not wrong more often: wrong answers stayed at 13.2%. The change is in naming depth. Version 7 more often gives the group where the experts named the genus, most of all "centric diatom, unidentified" for Thalassiosira (355 images), and more often names a class inside a group the experts used, such as Pseudo-nitzschia for "diatom, unidentified". Exact or coarser answers made up 76.2% of WOAC answers with version 7 against 80.3% with version 5.1; finer answers rose from 6.5% to 10.6%.

**Collections without a strip** were level: the change in wrong answers was within 0.5 points on four of the five. On Tara Oceans Polar Circle leg 06 (Ilulissat) wrong answers rose by 1.2 points (95% interval +0.8 to +1.6), most often detritus called "artefact or unclear". That collection has no strip, so we read it as the run-to-run variation of retraining.

**A ninth collection, scored after training.** UCSC's IFCB collection (557,810 labeled images, none in training) has no scale-bar strips. 60% of its labeled images fall in 44 of our classes; we scored up to 500 per class (21,637 images). The top class matched the expert 72.0% of the time with version 7 and 73.1% with version 5.1 (−1.1 points, 95% interval −1.4 to −0.8), and was wrong 19.9% against 20.8% (−0.9, −1.2 to −0.6). As on WOAC, version 7 more often gives the group than the genus: Ciliophora for Mesodinium, Dinophyceae for Scrippsiella, Dictyochales for Dictyocha. Group answers at 0.7 were wrong 13.0% of the time (version 5.1: 14.0%). Its weakest classes were Fragilariopsis, Proboscia, Heterosigma and Gymnodinium, all at or below 0.09 with both versions.

### Group answers

Each answer is scored against the expert label as exact (the labeled class), coarser (a group that holds the labeled class), finer (a class inside a group label) or wrong. With 8 views averaged:

| Images | Answer | Exact | Coarser | Finer | Wrong |
|---|---|---:|---:|---:|---:|
| Test (113,302) | Top class | 0.942 | 0.006 | 0.013 | 0.039 |
| Test | Group answer at 0.7 | 0.915 | 0.053 | 0.009 | 0.023 |
| Test | Group answer at 0.8 | 0.895 | 0.081 | 0.007 | 0.017 |
| 8 unseen collections (64,454) | Group answer at 0.7 | 0.817 | 0.092 | 0.027 | 0.065 |

At 0.7, 3.8% of test answers name a group rather than a class. The most common group answers are broad: "unidentified organism", Chromista, "unidentified particle" and "non-living particle". The threshold must stay below 0.9: training used label smoothing, which caps a class's probability near 0.9.

## Limitations

- **Unseen collections.** Expect about 84% top-class accuracy on a collection the model has not seen; across the 8 tested it ranged from 0.68 to 0.94, and on UCSC's collection, scored after training with every class counted equally, it was 0.72. Validate it on labeled images from your own instrument.
- **Naming depth.** Labs differ in how far they name cells: one names Thalassiosira where another writes "centric diatom". On a collection whose experts name more or less specifically than the training collections, exact matches fall even when answers are not wrong, as on WOAC April 2025.
- **Strips.** Only a strip along the bottom edge that is almost wholly white or black is cut. Other borders, text burned into the image, or a strip along another edge are left as they are.
- **Broad answers.** An unsure answer can be very broad, such as "unidentified organism". Read the five suggestions too.
- **Few test images.** Scores are unreliable for classes with few test images: Polykrikos (1), Proterythropsis (1), Katablepharis (4), Actinocyclus (4), Pseudochattonella (4), Stenosemella (5), Choanoflagellatea (6), Acanthoica (7) and Margalefidinium (8). Balanion, Paratontonia, Pleuronema, Tintinnopsis and Tontonia have none.
- **Weak classes.** Raphidophyceae (F1 0.50), Amoeba (0.71) and Meuniera (0.72) are weak on test images.
- **One-collection classes.** Seven classes come from a single collection: Balanion, Chrysotila, Levanderina, Nephroselmis, Paratontonia, Tenuicylindrus and Tintinnopsis. These may have learned that collection's imaging as much as the organism.
- **Expert review.** A classifier can assign an unfamiliar organism to a familiar class with high confidence. Treat its output as suggestions for expert review, and validate it on labeled images from your own instrument before using counts.

## All 163 classes

Acanthoica, Actinocyclus, Akashiwo, Alexandrium, Amoeba, Amphidinium, Amylax, Apedinella, Aphanizomenon, Aphanothece, Apocalathium, artefact or unclear, Asterionella, Asterionellopsis, Asteromphalus, Attheya, Bacillaria, Bacteriastrum, Bacterosira, Balanion, bead, Binuclearia, bubble, Calciopappus, Calciosolenia, centric diatom, unidentified, Cerataulina, Chaetoceros, Chaetoceros resting spore, Chloroplast, Choanoflagellatea, Chroococcales, Chroococcus, Chrysochromulina, Chrysotila, Ciliophora, Climacocylis, Coccolithophyceae, Corethron, Corymbellus, Coscinodiscus, Cryptophyceae, Cyclotella, Cylindrotheca, Cymatosiraceae, Cymbomonas, cyst, Dactyliosolen, Delphineis, detritus, diatom, unidentified, Diatoma, Dictyocha, Dictyochales, Dinobryon, Dinophyceae, Dinophysis, Diploneis, Ditylum, Dolichospermum/Anabaenopsis, Dunaliella, Entomoneis, Ephemera, Eucampia, Euglena, Euglenida, Euplotes, Eutintinnus, Eutreptiella, fiber, Fragilariopsis, Gephyrocapsa, Gonyaulax, green flagellate, unidentified, Guinardia, Gymnodinium, Gyrodinium, Halosphaera, Haptophyta, Haslea, Hemiaulus, Heterocapsa, Heterocyte, Heterosigma, Karenia, Katablepharis, Katodinium, Kryptoperidinium, Laboea, Lauderia, Leptocylindrus, Levanderina, Licmophora, Lingulaulax, Lithodesmium, Margalefidinium, Melosira, Membraneis, Meringosphaera, Mesodinium, Meuniera, Monoraphidium, Nanoneis, Navicula, Nephroselmis, Nitzschia, Nodularia, Octactis, Odontella, Oocystis, Ophiaster, Oscillatoriales, other non-living, Oxytoxum, Paralia, Paratontonia, Pauliella, pennate diatom, unidentified, Peridiniella, Phaeocystis, Plagiogrammopsis, Plagiolemma, Pleuronema, Pleurosigma, Polykrikos, Proboscia, Prorocentrum, Proterythropsis, Protoceratium, Protoperidinium, Pseudo-nitzschia, Pseudochattonella, Pseudopedinella, Pseudosolenia, Pterosperma, Pyramimonas, Raphidophyceae, Rhabdosphaera, Rhizaria, Rhizosolenia, Scenedesmus, Scrippsiella, Skeletonema, small flagellate, small unicells, Snowella/Woronichinia, Stenosemella, Stephanopyxis, Strombidium, Syracosphaera, Tenuicylindrus, Tetraselmis, Thalassionema, Thalassiosira, Tiarina, Tintinnina, Tintinnopsis, Tontonia, Torodinium, Trieres, Tripos, Warnowia, zooplankton

## Collections

We thank the teams who collected, labeled and shared these IFCB images. Images selected from each collection, by part; `ecotaxa-N` is [EcoTaxa](https://ecotaxa.obs-vlfr.fr/) project N.

**Terms, checked 15 December 2026.** "Not recorded" means that the EcoTaxa project states no license. Six EcoTaxa collections, which hold 8 of these projects, are published on GBIF under CC BY-NC 4.0. SMHI's 3 projects hold images it publishes under CC BY 4.0 as its IFCB reference library, and the Utö 2021 project holds images the Finnish Environment Institute publishes under CC BY 4.0. Earlier versions of this card listed these 12 projects as not recorded.

| Collection | Training | Validation | Test | Classes | Terms |
|---|---:|---:|---:|---:|---|
| ecotaxa-16503-ifcb-cgfs-2024-continuous | 68,913 | 5,415 | 10,431 | 64 | [CC BY-NC 4.0](https://doi.org/10.15468/cakj7h) |
| nes-plankton-ifcb-classifier-2022-training-data | 57,101 | 11,159 | 0 | 93 | open |
| ecotaxa-12844-reference-ifcb-takuvik-arctic-subarctic-phytoplank | 50,129 | 5,274 | 7,438 | 50 | not recorded |
| ecotaxa-14387-ifcb-la-perouse-may-2024 | 44,857 | 3,112 | 6,457 | 78 | not recorded |
| syke-plankton_ifcb_2025 | 42,770 | 4,444 | 3,758 | 63 | open |
| ecotaxa-10449-ifcb-la-perouse-may-2023 | 42,193 | 3,855 | 6,307 | 67 | not recorded |
| daplankton | 39,886 | 5,008 | 5,205 | 35 | open |
| ecotaxa-14079-ifcb-seinemo-2-stations | 38,817 | 3,885 | 6,994 | 52 | [CC BY-NC 4.0](https://doi.org/10.15468/hxtguu) |
| medplanktonset | 37,257 | 2,778 | 3,877 | 65 | open |
| ecotaxa-276-ifcb-naames01 | 37,134 | 3,010 | 3,973 | 53 | not recorded |
| ecotaxa-14388-ifcb-la-perouse-sept-2024 | 36,561 | 4,093 | 4,261 | 81 | not recorded |
| ecotaxa-22945-ifcb-carparc-continuous | 35,500 | 3,613 | 4,470 | 51 | not recorded |
| ecotaxa-12392-ifcb-apero | 30,086 | 2,312 | 3,576 | 42 | not recorded |
| ecotaxa-373-ifcb-naames02-station-2 | 22,494 | 2,574 | 2,895 | 34 | not recorded |
| ecotaxa-5635-ifcb-ut-2021-jerico-ri-gulf-of-finland-pilot-super | 21,387 | 1,855 | 1,392 | 31 | [CC BY 4.0](https://obis.org/dataset/d9c9d38f-add2-45dc-a3fe-234f46c1d41d) |
| ecotaxa-1283-ifcb-exports-niskins | 20,566 | 2,347 | 2,918 | 34 | not recorded |
| ecotaxa-647-ifcb-naames03-cultures | 20,353 | 2,260 | 110 | 8 | not recorded |
| ecotaxa-11915-ifcb-cgfs-2023-continuous | 20,187 | 1,188 | 3,582 | 65 | not recorded |
| ecotaxa-20092-ifcb-tara-europa-all-stations | 18,793 | 1,749 | 1,651 | 64 | not recorded |
| ecotaxa-12257-ifcb-ibts24-stations | 16,747 | 1,451 | 2,199 | 52 | [CC BY-NC 4.0](https://doi.org/10.15468/g4bg6g) |
| ecotaxa-899-ifcb110-smhi-imaging-flow-cytometry-data-from-smhi | 16,637 | 3,302 | 1,505 | 30 | [CC BY 4.0](https://doi.org/10.17044/scilifelab.25883455) |
| ecotaxa-12901-ifcb-seinemo-1-2024-continuous | 16,446 | 1,178 | 727 | 50 | [CC BY-NC 4.0](https://doi.org/10.15468/22xs5s) |
| ecotaxa-822-ifcb134-smhi-imaging-flow-cytometry-data-from-r-v- | 15,844 | 1,090 | 1,262 | 36 | [CC BY 4.0](https://doi.org/10.17044/scilifelab.25883455) |
| ecotaxa-14990-ifcb-cgfs-2024-stations | 14,737 | 1,897 | 1,398 | 66 | [CC BY-NC 4.0](https://doi.org/10.15468/cakj7h) |
| ecotaxa-16198-ra2403 | 11,430 | 426 | 1,436 | 35 | not recorded |
| ecotaxa-21629-ifcb-tara-europa-all-stations-copy | 11,304 | 1,483 | 1,135 | 64 | not recorded |
| ecotaxa-502-ifcb-naames02-station-5 | 11,230 | 1,639 | 1,701 | 43 | not recorded |
| smhi-ifcb-plankton-image-reference-library | 10,884 | 453 | 425 | 67 | open |
| ecotaxa-16347-ra2404 | 9,241 | 536 | 1,270 | 36 | not recorded |
| annotated-ifcb-plankton-image-library-from-the-northern-red- | 9,120 | 955 | 1,098 | 39 | open |
| ecotaxa-782-ifcb-naames-beads | 8,514 | 1,037 | 1,089 | 8 | not recorded |
| ecotaxa-12242-ifcb-dhyphyrad-srn-somlit | 8,352 | 762 | 1,096 | 57 | not recorded |
| ecotaxa-1277-ifcb-exports-cultures | 8,124 | 763 | 2,500 | 4 | not recorded |
| ecotaxa-289-ifcb-naames02-station-4 | 7,913 | 597 | 870 | 44 | not recorded |
| ecotaxa-22414-ifcb-carparc-stations | 7,799 | 618 | 540 | 48 | [CC BY-NC 4.0](https://doi.org/10.15468/mjstjz) |
| ecotaxa-11971-ifcb-ibts-2023-stations | 7,316 | 716 | 1,424 | 58 | [CC BY-NC 4.0](https://doi.org/10.15468/ecvwuc) |
| planktonzilla-17m | 6,734 | 29,209 | 423 | 22 | mixed-source compilation |
| ecotaxa-3309-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 6,515 | 212 | 392 | 22 | not recorded |
| ecotaxa-17396-ifcb-la-perouse-may-2025 | 6,491 | 695 | 1,151 | 56 | not recorded |
| ecotaxa-14868-ifcb-amundsen-2024-leg-5 | 6,211 | 268 | 857 | 46 | not recorded |
| womack-et-al.-plankton-imaging-benchmark-compilation | 5,688 | 16,440 | 80 | 44 | non-commercial or restricted |
| ecotaxa-21096-ifcb-marinnonet-roscoff | 5,541 | 88 | 202 | 34 | not recorded |
| ecotaxa-650-ifcb-naames03-in-line-stations | 4,658 | 320 | 583 | 28 | not recorded |
| ecotaxa-3299-ifcb-tara-oceans-polar-circle-leg-06-ilulissat-que | 4,572 | 440 | 502 | 47 | not recorded |
| ecotaxa-1409-ifcb-naames-03-all-and-04-ils-learning-subset-crea | 4,570 | 444 | 590 | 48 | not recorded |
| ecotaxa-3315-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 4,542 | 289 | 706 | 41 | not recorded |
| ecotaxa-649-ifcb-naames03-in-line-on-route | 3,677 | 388 | 529 | 26 | not recorded |
| ecotaxa-1280-ifcb-exports-inline-stnp | 3,601 | 339 | 563 | 24 | not recorded |
| ecotaxa-424-ifcb-naames02-station-1 | 3,256 | 294 | 783 | 30 | not recorded |
| ecotaxa-14077-ifcb-biotherm | 3,140 | 314 | 410 | 28 | not recorded |
| ecotaxa-3326-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 2,894 | 216 | 279 | 56 | not recorded |
| ecotaxa-17820-woac-april-2025 | 2,699 | 162 | 320 | 36 | not recorded |
| ecotaxa-3334-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 2,188 | 226 | 332 | 17 | not recorded |
| ecotaxa-12370-ifcb-seinemo-1-2024-stations | 2,140 | 115 | 604 | 41 | [CC BY-NC 4.0](https://doi.org/10.15468/22xs5s) |
| ecotaxa-642-ifcb-naames03-micro-layer | 2,103 | 38 | 274 | 19 | not recorded |
| ecotaxa-12176-ifcb-cgfs-2023-stations | 2,088 | 298 | 549 | 60 | not recorded |
| ecotaxa-14392-ifcb134-smhi-imaging-flow-cytometry-data-from-r-v- | 1,838 | 69 | 121 | 44 | [CC BY 4.0](https://doi.org/10.17044/scilifelab.25883455) |
| ecotaxa-425-ifcb-naames02-station-0 | 1,692 | 289 | 146 | 29 | not recorded |
| ecotaxa-799-ifcb-oo2017 | 1,683 | 35 | 298 | 33 | not recorded |
| ecotaxa-3297-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 1,552 | 78 | 160 | 33 | not recorded |
| ecotaxa-3314-ifcb-tara-oceans-polar-circle-leg-02-tromso-murman | 1,411 | 667 | 87 | 25 | not recorded |
| ecotaxa-7276-ifcb-arctic-habs2022 | 1,353 | 284 | 54 | 21 | not recorded |
| ecotaxa-3290-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 1,287 | 261 | 83 | 29 | not recorded |
| ecotaxa-3318-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 1,268 | 100 | 258 | 38 | not recorded |
| ecotaxa-14952-incubations-amundsen-2024-ifcb-laubiss | 1,072 | 7 | 95 | 14 | not recorded |
| ecotaxa-3313-ifcb-tara-oceans-polar-circle-leg-07-quebec-lorien | 859 | 133 | 123 | 26 | not recorded |
| ecotaxa-446-ifcb-peacetime | 774 | 94 | 112 | 29 | not recorded |
| ecotaxa-14915-incubations-amundsen-2024-ifcb-lb | 691 | 268 | 61 | 20 | not recorded |
| ecotaxa-3302-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 670 | 23 | 65 | 18 | not recorded |
| ecotaxa-3324-ifcb-tara-oceans-polar-circle-leg-06-ilulissat-que | 629 | 35 | 76 | 25 | not recorded |
| ecotaxa-3335-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 601 | 57 | 166 | 16 | not recorded |
| ecotaxa-3321-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 467 | 34 | 87 | 21 | not recorded |
| ecotaxa-3294-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 451 | 89 | 40 | 14 | not recorded |
| ecotaxa-21068-tp-m1-2026-ifcb | 315 | 0 | 0 | 16 | not recorded |
| ecotaxa-3320-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 269 | 8 | 33 | 15 | not recorded |
| ecotaxa-3325-ifcb-tara-oceans-polar-circle-leg-06-ilulissat-que | 188 | 9 | 21 | 20 | not recorded |
| ecotaxa-3339-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 180 | 4 | 13 | 12 | not recorded |
| ecotaxa-3307-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 156 | 5 | 37 | 14 | not recorded |
| ecotaxa-3293-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 156 | 0 | 0 | 6 | not recorded |
| ecotaxa-16715-cbsmea | 101 | 8 | 0 | 10 | not recorded |
| ecotaxa-2800-spurs2-ifcb-ctd | 89 | 20 | 13 | 20 | not recorded |
| ecotaxa-14232-ifcb-tara-europa-leg-1 | 86 | 6 | 16 | 2 | not recorded |
| ecotaxa-16975-ifcb-tara-europa-leg-2 | 54 | 4 | 6 | 6 | not recorded |
| ecotaxa-2248-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 45 | 53 | 0 | 5 | not recorded |
| ecotaxa-3147-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 22 | 0 | 22 | 9 | not recorded |
| ecotaxa-3301-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 20 | 0 | 0 | 7 | not recorded |
| ecotaxa-3337-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 18 | 0 | 1 | 7 | not recorded |
| ecotaxa-3322-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 16 | 0 | 4 | 6 | not recorded |
| ecotaxa-3308-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 16 | 0 | 0 | 5 | not recorded |
| ecotaxa-3292-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 12 | 0 | 0 | 6 | not recorded |
| ecotaxa-3331-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 12 | 0 | 0 | 2 | not recorded |
| ecotaxa-3306-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 6 | 0 | 0 | 3 | not recorded |
| ecotaxa-3312-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 6 | 0 | 0 | 2 | not recorded |
| ecotaxa-3323-ifcb-tara-oceans-polar-circle-leg-06-ilulissat-que | 6 | 0 | 0 | 6 | not recorded |
| ecotaxa-3340-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 6 | 0 | 0 | 2 | not recorded |
| ecotaxa-1284-ifcb-exports-towfish | 5 | 0 | 0 | 1 | not recorded |
| ecotaxa-3300-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 4 | 0 | 0 | 1 | not recorded |
| ecotaxa-14445-lugol-fixed-phytoplankton-shiraho-reef | 3 | 0 | 1 | 1 | not recorded |
| ecotaxa-3296-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 2 | 1 | 0 | 2 | not recorded |
| ecotaxa-3289-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 2 | 0 | 0 | 2 | not recorded |
| ecotaxa-3345-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 2 | 0 | 0 | 1 | not recorded |
| ecotaxa-3332-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 1 | 0 | 4 | 2 | not recorded |
| ecotaxa-3305-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3311-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3338-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3341-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3342-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-639-ifcb-naames03-niskin | 0 | 39 | 0 | 7 | not recorded |
| **All 108** | **980,031** | **142,309** | **113,302** | 163 | |

## Changes in version 7

Version 7.0.0 replaces 5.1.0.

- **What is the same:** the 163 classes, the class tree, the training, validation and test images, the ConvNeXt-Tiny backbone, the augmentation, the loss for group labels, the 8-view averaging and the 0.7 threshold.
- **What changed: scale-bar strips are cut off.** Some EcoTaxa exports draw a white or black strip with a scale bar under each image. Version 7 finds such a strip along the bottom edge and cuts it off, with the padding beside it, before framing the cell, in training and in the hosted service alike. The reply's `scale_bar_strip_removed` says whether it did.
- **Why:** with the strip left on, the model can learn the strip as a sign of a few projects' common classes, and an image with an unfamiliar strip looks unlike anything it has seen. On the 8 collections held out from training, accuracy rose from 0.814 to 0.843 (+0.029, 95% interval +0.027 to +0.032), and wrong group answers at 0.7 fell from 7.0% to 6.5%. The gain is on the three held-out collections with strips; on WOAC April 2025 exact matches fell, because version 7 names cells there less specifically than its experts did.
- **On the test images the release models are level:** accuracy 0.940 against 0.941 (difference −0.001, 95% interval −0.002 to +0.001); macro-F1 0.932 against 0.930.

## Changes in version 5.1

Version 5.1.0 replaced 5.0.0 on 1 December 2026. Half of the loss for an image labeled only with a group, such as "centric diatom, unidentified", credits any class inside the group. On the 8 held-out collections accuracy rose from 0.804 to 0.814. See [version 5.1's card](ifcb_classifier_v5.md#changes-in-version-51).

## Changes from version 3

| | Version 3 | Version 7 |
|---|---|---|
| Architecture | EfficientNet-B0, 4.18 million parameters | ConvNeXt-Tiny, 27.9 million parameters |
| Classes | 134, with at least 500 training images each | 163, with at least 100 (from at least 3 collections when under 500): 31 added, 2 merged into others |
| Training images | 965,396 | 980,031 |
| Input | The image as given | Any scale-bar strip along the bottom edge cut off first |
| Augmentation | Flips, quarter turns, small contrast and brightness changes | Also magnification, blur, gamma, noise and stronger contrast and brightness changes; collection balancing within each class |
| Answer | Five classes | Five classes averaged over 8 views, plus one class or group answer at 0.7 |
| Test accuracy | 0.948 on 111,705 images | 0.940 on 113,302 images (different test images and classes) |
| Unseen collections | About 70% (version 2's held-out groups) | 0.843 on 8 held-out collections (version 7's recipe) |
| ONNX file | 16.7 MB | 112 MB |
