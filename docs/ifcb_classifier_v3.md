# SIG.AI IFCB Classifier v3: model card and results

Version 3.0.0, 29 November 2026. [Model card on ocean.sig.ai](https://ocean.sig.ai/ifcb-classifier.html)

The SIG.AI IFCB Classifier identifies single Imaging FlowCytobot (IFCB) images. It names phytoplankton and microzooplankton at genus level where it can, and otherwise a higher group, detritus or an imaging artifact. Version 3 has 134 classes.

**Access.** Anyone can classify an image with the [hosted trial](https://ocean.sig.ai/ifcb-classifier.html#try), which runs on SIG.AI's server, and research agents can call the same service through the SIG.AI Ocean MCP server's `classify_ifcb` tool. SIG.AI keeps images people send to the trial, with their agreement ([data and privacy](https://ocean.sig.ai/data-and-privacy.html#uploads)). The weights are not public. Researchers can request the current model by email to [ocean@sig.ai](mailto:ocean@sig.ai). Please give your name, institution and intended use. Academic use is free with citation and credit to SIG.AI. Commercial use needs an agreement with SIG.AI. See the [license](../LICENSE) and [how to cite](../CITATION.cff).

## Summary

- **On new samples from its training collections, v3 is right 94.8% of the time.** That is 111,705 test images; top-5 accuracy is 99.7% and macro-F1 0.945.
- **On a collection it has not seen, expect about 70%.** This estimate comes from version 2, which held out four collection groups and scored 0.695 on them. Version 3 has not been tested on an unseen collection.
- **Where version 2 was trained, version 3 is just as good.** On 64,451 test images neither model saw, both are right 96.4% of the time.
- **Labeled images from a collection matter most.** On images from the four groups that version 2 never saw, version 2 scored 0.709 and version 3 scored 0.972. Version 3 had trained on other samples from the same collections.
- **On collections that neither model had seen, version 2 did better than WHOI's Northeast Shelf IFCB v2.4 classifier.** On the 54 classes both models name, version 2 scored 0.748 and WHOI 0.680. The difference is +0.068, with a 95% interval of +0.017 to +0.127.

## Model

| | |
|---|---|
| Architecture | EfficientNet-B0 (torchvision), fine-tuned from ImageNet weights; 4.18 million parameters |
| Input | One grayscale IFCB region of interest, centered on a 192 × 192 canvas filled with the median gray of its border. A cell smaller than the canvas keeps its own pixel scale, since size tells many taxa apart; a larger one is scaled down to fit. |
| Output | Probabilities over 134 classes |
| Training | 965,396 images, at most 20,000 per class. 3 hours on one NVIDIA L40S: 240,811 steps of 128 images, with flips, quarter turns and small contrast and brightness changes. The checkpoint with the best validation macro-F1 (0.933) was kept. |
| Files, on request | ONNX model (16.7 MB, opset 17, input normalization included); PyTorch checkpoint; class list; release record with SHA-256 checksums |

## Training data

**Collections.** The images come from 108 IFCB collections:
- 100 EcoTaxa projects;
- WHOI's Northeast Shelf 2022 training set;
- SYKE's 2025 IFCB set, DAPlankton and MedPlanktonSet;
- the SMHI IFCB reference library and the Northern Red Sea library;
- two compilations, Planktonzilla-17M and the Womack et al. benchmark.

**Duplicates.** An image found in several collections, for example in a compilation and in its original set, was used once, from the original set. The 1.2 million selected images were drawn from 10.6 million distinct labeled IFCB images.

**Labels** were matched to WoRMS:
- Species-level labels are classed at their genus, because collections disagree far more often on species than on genera. Labels above genus, such as "Ciliophora", stay as they are.
- Non-living labels are grouped: detritus, bead, bubble, fiber, artefact or unclear, and other non-living.
- EcoTaxa's temporary categories and labels marked "to check" were left out.
- Catch-all labels that different collections use for the same thing were merged, for example cryptophyte genera into Cryptophyceae.
- A class needs at least 500 training images.

**Splits.** Each collection's own train, validation and test split was used where it has one. Otherwise images were split by IFCB sample (bin), so no water sample appears on both sides.

**Licenses.** Each collection keeps its own terms. For the selected images:

| Terms | Images |
|---|---:|
| Open | 290,570 |
| Mixed-source compilation | 36,408 |
| Non-commercial or restricted | 234,582 |
| Not recorded (mostly EcoTaxa projects) | 655,882 |

Check the source terms before any commercial use. The table at the end lists every collection.

## Results

### Test: new samples from the training collections

| Images | Accuracy | Top-5 accuracy | Macro-F1 |
|---:|---:|---:|---:|
| 111,705 | **0.948** | 0.997 | 0.945 |

Test images are capped at 2,500 per class. So rare classes count far more than they would in a real sample, and accuracy on a real sample depends on which classes are common in it.

**By collection** (the 25 largest test sets). `ecotaxa-N` is EcoTaxa project N.

| Collection | Test images | Accuracy |
|---|---:|---:|
| ecotaxa-16503-ifcb-cgfs-2024-continuous | 10,482 | 0.904 |
| ecotaxa-12844-reference-ifcb-takuvik-arctic-subarctic-phytoplank | 7,612 | 0.953 |
| ecotaxa-14079-ifcb-seinemo-2-stations | 6,947 | 0.928 |
| ecotaxa-14387-ifcb-la-perouse-may-2024 | 6,347 | 0.973 |
| ecotaxa-10449-ifcb-la-perouse-may-2023 | 6,229 | 0.967 |
| daplankton | 5,188 | 0.995 |
| ecotaxa-22945-ifcb-carparc-continuous | 4,556 | 0.900 |
| ecotaxa-14388-ifcb-la-perouse-sept-2024 | 4,142 | 0.980 |
| ecotaxa-276-ifcb-naames01 | 3,872 | 0.938 |
| medplanktonset | 3,794 | 0.991 |
| syke-plankton_ifcb_2025 | 3,668 | 0.987 |
| ecotaxa-12392-ifcb-apero | 3,416 | 0.994 |
| ecotaxa-11915-ifcb-cgfs-2023-continuous | 3,373 | 0.955 |
| ecotaxa-373-ifcb-naames02-station-2 | 2,899 | 0.962 |
| ecotaxa-1283-ifcb-exports-niskins | 2,891 | 0.910 |
| ecotaxa-1277-ifcb-exports-cultures | 2,500 | 0.992 |
| ecotaxa-12257-ifcb-ibts24-stations | 2,206 | 0.948 |
| ecotaxa-20092-ifcb-tara-europa-all-stations | 1,698 | 0.957 |
| ecotaxa-502-ifcb-naames02-station-5 | 1,659 | 0.951 |
| ecotaxa-899-ifcb110-smhi-imaging-flow-cytometry-data-from-smhi | 1,518 | 0.993 |
| ecotaxa-5635-ifcb-ut-2021-jerico-ri-gulf-of-finland-pilot-super | 1,463 | 0.990 |
| ecotaxa-11971-ifcb-ibts-2023-stations | 1,457 | 0.929 |
| ecotaxa-16198-ra2403 | 1,422 | 0.878 |
| ecotaxa-14990-ifcb-cgfs-2024-stations | 1,402 | 0.875 |
| ecotaxa-16347-ra2404 | 1,304 | 0.906 |

**Most frequent confusions.** All are look-alikes, or the same organism named at a different depth:

| True class | Predicted | Images |
|---|---|---:|
| Phaeocystis | small flagellate | 329 |
| small flagellate | Phaeocystis | 240 |
| detritus | artefact or unclear | 136 |
| diatom, unidentified | Cerataulina | 124 |
| artefact or unclear | small unicells | 107 |
| artefact or unclear | detritus | 103 |
| Dinophyceae | Gymnodinium | 77 |
| centric diatom, unidentified | Thalassiosira | 73 |
| Thalassiosira | centric diatom, unidentified | 68 |
| Pseudo-nitzschia | pennate diatom, unidentified | 67 |

**Weakest classes** (F1):

| Class | Test images | F1 |
|---|---:|---:|
| Pseudochattonella | 4 | 0.222 |
| Stenosemella | 5 | 0.727 |
| Amoeba | 16 | 0.743 |
| Laboea | 21 | 0.789 |
| Coscinodiscus | 253 | 0.810 |
| Phaeocystis | 2,500 | 0.817 |
| artefact or unclear | 2,500 | 0.817 |
| diatom, unidentified | 2,500 | 0.843 |
| Euglena | 175 | 0.846 |
| detritus | 2,500 | 0.853 |

### Versions 2 and 3 on the same images

Both versions split the data the same way. So an image in version 3's test part that is also in version 2's test or held-out part was never trained on by either model. 69,695 images qualify. All belong to classes both versions have.

| Images | Count | Classes | v2 | v3 | v3 − v2 (95% interval, classes resampled) |
|---|---:|---:|---:|---:|---|
| Collections both versions trained on | 64,451 | 104 | 0.964 | 0.964 | +0.000 (−0.001 to +0.002) |
| Four groups version 2 never saw | 5,244 | 77 | 0.709 | **0.972** | +0.262 (+0.185 to +0.354) |
| MedPlanktonSet | 2,070 | 37 | 0.712 | 0.991 | +0.279 (+0.152 to +0.422) |
| Northern Red Sea | 133 | 6 | 0.323 | 0.962 | +0.639 (+0.013 to +0.951) |
| SMHI | 1,387 | 44 | 0.790 | 0.984 | +0.194 (+0.098 to +0.311) |
| Tara Oceans Polar Circle | 1,654 | 50 | 0.669 | 0.938 | +0.268 (+0.145 to +0.401) |

The second row is not a contest between models. For version 2 those collections were new, while version 3 had trained on other samples from them. So the row measures what a collection's own labeled images are worth. Part of the gain is learning how each team names things, for example whether it labels to genus or stops at Dinophyceae.

No class with 100 or more shared images changed by more than 0.05 on the collections both versions trained on.

### What to expect on a new collection

**Version 2 on held-out groups.** Version 2 was trained with four collection groups held out: 51 sets, covering the Mediterranean, the northern Red Sea, the Skagerrak, Kattegat and Baltic, and the Arctic. Its scores on them remain the best estimate for version 3 on a new collection:

| Held-out group | Images | Accuracy | Top-5 | Macro-F1 |
|---|---:|---:|---:|---:|
| All four | 96,170 | 0.695 | 0.894 | 0.561 |
| MedPlanktonSet (Mediterranean) | 31,620 | 0.708 | 0.908 | 0.682 |
| Northern Red Sea | 5,230 | 0.569 | 0.725 | 0.534 |
| SMHI (Skagerrak, Kattegat, Baltic) | 29,681 | 0.729 | 0.923 | 0.614 |
| Tara Oceans Polar Circle (Arctic) | 29,639 | 0.668 | 0.879 | 0.519 |

Version 3 may do a little better, because it has seen more collections, but that is untested. Many of the errors are disagreements about label depth rather than failures to recognize a cell. For example, Heterocapsa was called Dinophyceae and Haslea "pennate diatom, unidentified".

**Version 2 against WHOI.** Version 2 and WHOI's Northeast Shelf IFCB v2.4 classifier scored the same held-out images, at most 150 per class and group. WHOI's 155 labels were mapped to version 2's classes with the same WoRMS rules used for training. Only classes both models name were scored. Neither model had trained on these collections.

| Held-out group | Classes | Images | v2 | WHOI v2.4 | Difference (95% interval) |
|---|---:|---:|---:|---:|---|
| All four | 54 | 14,080 | **0.748** | 0.680 | +0.068 (+0.017 to +0.127) |
| MedPlanktonSet | 35 | 4,440 | 0.778 | 0.739 | +0.039 (−0.021 to +0.102) |
| Northern Red Sea | 5 | 661 | 0.688 | 0.673 | +0.015 (−0.029 to +0.072) |
| SMHI | 41 | 4,420 | 0.803 | 0.767 | +0.036 (−0.067 to +0.128) |
| Tara Oceans Polar Circle | 45 | 4,559 | 0.675 | 0.541 | +0.133 (+0.027 to +0.237) |

- **Preprocessing check.** On 600 images from its own training set, WHOI scored 0.988 with this preprocessing.
- **Where WHOI was better.** WHOI did better on 18 of 51 classes with at least 20 images, notably Dactyliosolen, Kryptoperidinium, Amphidinium and Lauderia.
- **Version 3 coverage.** Version 3 can name 124 of WHOI's 155 labels, 13 more than version 2. The 31 still without a class are mostly ciliates and tintinnids (12 labels), with Akashiwo, Polykrikos, Odontella, Bacillaria, Trichodesmium and zooplankton.

### The 30 classes new in version 3

Lowering the minimum from 1,000 to 500 training images added these classes:
- **Dinoflagellates:** Ceratium, Gonyaulax, Karenia, Levanderina, Lingulaulax, Proterythropsis, Warnowia.
- **Ciliates:** Balanion, Climacocylis, Paratontonia, Tintinnopsis.
- **Haptophytes:** Acanthoica, Chrysotila, Corymbellus, Gephyrocapsa, Syracosphaera.
- **Diatoms:** Ceratoneis, Ephemera, Nanoneis, Plagiogrammopsis, Pseudosolenia, Tenuicylindrus, Trieres.
- **Cyanobacteria:** Chroococcus, Nodularia.
- **Other:** Amoeba, Meringosphaera, Pterosperma, cyst, and green flagellate, unidentified.

24 of the 27 new classes with test images score F1 0.90 or more; the median is 0.98. These test images come from the same collections as the training images, so the scores say nothing about other collections. Balanion, Paratontonia and Tintinnopsis each come from one collection and have no test images.

Six version 2 classes were merged into others: Teleaulax into Cryptophyceae, dinophyceae-round into Dinophyceae, Euglenozoa into Euglenida, Rhabdosphaeraceae into Coccolithophyceae, and dark sphere and elongated into artefact or unclear.

## Limitations

- **Unseen collections.** Version 3 was trained on every labeled IFCB collection we have, so it has not been tested on one it has not seen.
- **Naming splits.** Collections follow different taxonomies, so two pairs of classes partly hold the same organisms:
  - Ceratium and Tripos: 14 collections still use Ceratium for species now placed in Tripos.
  - Ceratoneis and Cylindrotheca: 11 collections label Cylindrotheca closterium as Ceratoneis closterium.

  Add each pair's probabilities and report one name. The release record lists both pairs.
- **Few test images.** Scores are unreliable for classes with few test images: Proterythropsis (1), Pseudochattonella (4), Stenosemella (5), Acanthoica (7), Meringosphaera (13), Amoeba (16) and Laboea (21). Balanion, Paratontonia and Tintinnopsis have none.
- **One-collection classes.** Seven classes come from a single collection: Balanion, Chrysotila, Gephyrocapsa, Levanderina, Paratontonia, Tenuicylindrus and Tintinnopsis. These may have learned that collection's imaging as much as the organism.
- **Expert review.** A classifier can assign an unfamiliar organism to a familiar class with high confidence. Treat its output as suggestions for expert review, and validate it on labeled images from your own instrument before using counts.

## All 134 classes

Acanthoica, Alexandrium, Amoeba, Amphidinium, Apedinella, Aphanizomenon, Apocalathium, Asterionella, Asterionellopsis, Asteromphalus, Attheya, Bacteriastrum, Bacterosira, Balanion, Calciopappus, Cerataulina, Ceratium, Ceratoneis, Chaetoceros, Chloroplast, Chroococcales, Chroococcus, Chrysochromulina, Chrysotila, Ciliophora, Climacocylis, Coccolithophyceae, Corethron, Corymbellus, Coscinodiscus, Cryptophyceae, Cyclotella, Cylindrotheca, Cymatosiraceae, Dactyliosolen, Delphineis, Diatoma, Dictyocha, Dictyochales, Dinobryon, Dinophyceae, Dinophysis, Diploneis, Ditylum, Dolichospermum/Anabaenopsis, Dunaliella, Entomoneis, Ephemera, Eucampia, Euglena, Euglenida, Eutintinnus, Eutreptiella, Fragilariopsis, Gephyrocapsa, Gonyaulax, Guinardia, Gymnodinium, Gyrodinium, Haptophyta, Haslea, Hemiaulus, Heterocapsa, Heterosigma, Karenia, Katodinium, Kryptoperidinium, Laboea, Lauderia, Leptocylindrus, Levanderina, Licmophora, Lingulaulax, Margalefidinium, Melosira, Membraneis, Meringosphaera, Mesodinium, Monoraphidium, Nanoneis, Navicula, Nephroselmis, Nitzschia, Nodularia, Octactis, Oocystis, Oscillatoriales, Oxytoxum, Paralia, Paratontonia, Pauliella, Peridiniella, Phaeocystis, Plagiogrammopsis, Pleurosigma, Proboscia, Prorocentrum, Proterythropsis, Protoperidinium, Pseudo-nitzschia, Pseudochattonella, Pseudopedinella, Pseudosolenia, Pterosperma, Pyramimonas, Rhizosolenia, Scrippsiella, Skeletonema, Snowella/Woronichinia, Stenosemella, Strombidium, Syracosphaera, Tenuicylindrus, Tetraselmis, Thalassionema, Thalassiosira, Tintinnopsis, Torodinium, Trieres, Tripos, Warnowia, artefact or unclear, bead, bubble, centric diatom (unidentified), cyst, detritus, diatom (unidentified), fiber, green flagellate (unidentified), other non-living, pennate diatom (unidentified), small flagellate, small unicells.

## Collections

We thank the teams who collected, labeled and shared these IFCB images. Images selected from each collection, by part; `ecotaxa-N` is [EcoTaxa](https://ecotaxa.obs-vlfr.fr/) project N.

**Terms, checked 15 December 2026.** "Not recorded" means that the EcoTaxa project states no license. Six EcoTaxa collections, which hold 8 of these projects, are published on GBIF under CC BY-NC 4.0. SMHI's 3 projects hold images it publishes under CC BY 4.0 as its IFCB reference library, and the Utö 2021 project holds images the Finnish Environment Institute publishes under CC BY 4.0. Earlier versions of this card listed these 12 projects as not recorded.

| Collection | Training | Validation | Test | Classes | Terms |
|---|---:|---:|---:|---:|---|
| ecotaxa-16503-ifcb-cgfs-2024-continuous | 69,359 | 5,452 | 10,482 | 56 | [CC BY-NC 4.0](https://doi.org/10.15468/cakj7h) |
| nes-plankton-ifcb-classifier-2022-training-data | 54,426 | 10,576 | 0 | 75 | open |
| ecotaxa-12844-reference-ifcb-takuvik-arctic-subarctic-phytoplank | 50,193 | 5,275 | 7,612 | 46 | not recorded |
| ecotaxa-14387-ifcb-la-perouse-may-2024 | 44,686 | 3,067 | 6,347 | 67 | not recorded |
| ecotaxa-10449-ifcb-la-perouse-may-2023 | 42,340 | 3,787 | 6,229 | 56 | not recorded |
| syke-plankton_ifcb_2025 | 42,139 | 4,369 | 3,668 | 53 | open |
| daplankton | 39,532 | 4,987 | 5,188 | 31 | open |
| ecotaxa-14079-ifcb-seinemo-2-stations | 38,745 | 3,932 | 6,947 | 47 | [CC BY-NC 4.0](https://doi.org/10.15468/hxtguu) |
| ecotaxa-14388-ifcb-la-perouse-sept-2024 | 36,066 | 4,091 | 4,142 | 68 | not recorded |
| ecotaxa-276-ifcb-naames01 | 36,918 | 2,915 | 3,872 | 48 | not recorded |
| ecotaxa-22945-ifcb-carparc-continuous | 35,298 | 3,606 | 4,556 | 47 | not recorded |
| medplanktonset | 35,974 | 2,681 | 3,794 | 52 | open |
| planktonzilla-17m | 6,763 | 29,215 | 430 | 22 | mixed-source compilation |
| ecotaxa-12392-ifcb-apero | 28,785 | 2,074 | 3,416 | 37 | not recorded |
| ecotaxa-373-ifcb-naames02-station-2 | 22,684 | 2,637 | 2,899 | 31 | not recorded |
| ecotaxa-1283-ifcb-exports-niskins | 20,464 | 2,333 | 2,891 | 31 | not recorded |
| ecotaxa-5635-ifcb-ut-2021-jerico-ri-gulf-of-finland-pilot-super | 21,445 | 1,838 | 1,463 | 26 | [CC BY 4.0](https://obis.org/dataset/d9c9d38f-add2-45dc-a3fe-234f46c1d41d) |
| ecotaxa-11915-ifcb-cgfs-2023-continuous | 18,801 | 1,052 | 3,373 | 54 | not recorded |
| ecotaxa-647-ifcb-naames03-cultures | 20,386 | 2,285 | 111 | 7 | not recorded |
| ecotaxa-20092-ifcb-tara-europa-all-stations | 18,877 | 1,755 | 1,698 | 54 | not recorded |
| womack-et-al.-plankton-imaging-benchmark-compilation | 5,684 | 16,377 | 82 | 35 | non-commercial or restricted |
| ecotaxa-899-ifcb110-smhi-imaging-flow-cytometry-data-from-smhi | 16,665 | 3,343 | 1,518 | 29 | [CC BY 4.0](https://doi.org/10.17044/scilifelab.25883455) |
| ecotaxa-12257-ifcb-ibts24-stations | 16,604 | 1,427 | 2,206 | 49 | [CC BY-NC 4.0](https://doi.org/10.15468/g4bg6g) |
| ecotaxa-14990-ifcb-cgfs-2024-stations | 14,766 | 1,946 | 1,402 | 56 | [CC BY-NC 4.0](https://doi.org/10.15468/cakj7h) |
| ecotaxa-822-ifcb134-smhi-imaging-flow-cytometry-data-from-r-v- | 15,773 | 1,041 | 1,253 | 29 | [CC BY 4.0](https://doi.org/10.17044/scilifelab.25883455) |
| ecotaxa-12901-ifcb-seinemo-1-2024-continuous | 16,243 | 1,102 | 690 | 46 | [CC BY-NC 4.0](https://doi.org/10.15468/22xs5s) |
| ecotaxa-502-ifcb-naames02-station-5 | 11,229 | 1,583 | 1,659 | 37 | not recorded |
| ecotaxa-21629-ifcb-tara-europa-all-stations-copy | 11,089 | 1,438 | 1,108 | 56 | not recorded |
| ecotaxa-16198-ra2403 | 11,465 | 415 | 1,422 | 31 | not recorded |
| ecotaxa-1277-ifcb-exports-cultures | 8,101 | 721 | 2,500 | 4 | not recorded |
| ecotaxa-16347-ra2404 | 9,277 | 569 | 1,304 | 33 | not recorded |
| smhi-ifcb-plankton-image-reference-library | 10,306 | 413 | 380 | 57 | open |
| ecotaxa-782-ifcb-naames-beads | 8,487 | 1,061 | 1,041 | 7 | not recorded |
| ecotaxa-12242-ifcb-dhyphyrad-srn-somlit | 7,985 | 724 | 1,041 | 50 | not recorded |
| ecotaxa-11971-ifcb-ibts-2023-stations | 7,322 | 703 | 1,457 | 51 | [CC BY-NC 4.0](https://doi.org/10.15468/ecvwuc) |
| ecotaxa-289-ifcb-naames02-station-4 | 7,837 | 634 | 850 | 38 | not recorded |
| ecotaxa-22414-ifcb-carparc-stations | 7,662 | 593 | 556 | 46 | [CC BY-NC 4.0](https://doi.org/10.15468/mjstjz) |
| ecotaxa-17396-ifcb-la-perouse-may-2025 | 6,441 | 682 | 1,161 | 49 | not recorded |
| ecotaxa-3309-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 6,545 | 228 | 386 | 22 | not recorded |
| ecotaxa-14868-ifcb-amundsen-2024-leg-5 | 5,940 | 254 | 831 | 42 | not recorded |
| annotated-ifcb-plankton-image-library-from-the-northern-red- | 4,827 | 479 | 425 | 14 | open |
| ecotaxa-21096-ifcb-marinnonet-roscoff | 5,392 | 80 | 206 | 30 | not recorded |
| ecotaxa-650-ifcb-naames03-in-line-stations | 4,780 | 350 | 545 | 27 | not recorded |
| ecotaxa-3315-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 4,562 | 298 | 705 | 39 | not recorded |
| ecotaxa-1409-ifcb-naames-03-all-and-04-ils-learning-subset-crea | 4,489 | 441 | 569 | 43 | not recorded |
| ecotaxa-3299-ifcb-tara-oceans-polar-circle-leg-06-ilulissat-que | 4,528 | 459 | 493 | 45 | not recorded |
| ecotaxa-649-ifcb-naames03-in-line-on-route | 3,677 | 388 | 562 | 25 | not recorded |
| ecotaxa-1280-ifcb-exports-inline-stnp | 3,598 | 332 | 552 | 23 | not recorded |
| ecotaxa-424-ifcb-naames02-station-1 | 3,274 | 291 | 769 | 28 | not recorded |
| ecotaxa-14077-ifcb-biotherm | 3,283 | 307 | 393 | 27 | not recorded |
| ecotaxa-3326-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 2,874 | 239 | 288 | 55 | not recorded |
| ecotaxa-17820-woac-april-2025 | 2,560 | 163 | 285 | 33 | not recorded |
| ecotaxa-12370-ifcb-seinemo-1-2024-stations | 2,140 | 119 | 584 | 40 | [CC BY-NC 4.0](https://doi.org/10.15468/22xs5s) |
| ecotaxa-12176-ifcb-cgfs-2023-stations | 1,937 | 298 | 561 | 49 | not recorded |
| ecotaxa-3334-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 2,210 | 236 | 331 | 17 | not recorded |
| ecotaxa-642-ifcb-naames03-micro-layer | 2,090 | 38 | 268 | 19 | not recorded |
| ecotaxa-425-ifcb-naames02-station-0 | 1,716 | 295 | 159 | 26 | not recorded |
| ecotaxa-3314-ifcb-tara-oceans-polar-circle-leg-02-tromso-murman | 1,417 | 660 | 82 | 24 | not recorded |
| ecotaxa-14392-ifcb134-smhi-imaging-flow-cytometry-data-from-r-v- | 1,853 | 80 | 134 | 43 | [CC BY 4.0](https://doi.org/10.17044/scilifelab.25883455) |
| ecotaxa-799-ifcb-oo2017 | 1,711 | 34 | 306 | 32 | not recorded |
| ecotaxa-3297-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 1,550 | 74 | 144 | 33 | not recorded |
| ecotaxa-7276-ifcb-arctic-habs2022 | 1,373 | 273 | 61 | 19 | not recorded |
| ecotaxa-3318-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 1,259 | 112 | 278 | 36 | not recorded |
| ecotaxa-3290-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 1,257 | 253 | 77 | 26 | not recorded |
| ecotaxa-14952-incubations-amundsen-2024-ifcb-laubiss | 1,075 | 3 | 103 | 14 | not recorded |
| ecotaxa-3313-ifcb-tara-oceans-polar-circle-leg-07-quebec-lorien | 867 | 124 | 121 | 25 | not recorded |
| ecotaxa-14915-incubations-amundsen-2024-ifcb-lb | 729 | 261 | 58 | 19 | not recorded |
| ecotaxa-446-ifcb-peacetime | 666 | 69 | 125 | 24 | not recorded |
| ecotaxa-3335-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 601 | 66 | 159 | 16 | not recorded |
| ecotaxa-3302-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 674 | 14 | 67 | 17 | not recorded |
| ecotaxa-3321-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 495 | 43 | 87 | 22 | not recorded |
| ecotaxa-3294-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 474 | 89 | 51 | 13 | not recorded |
| ecotaxa-3324-ifcb-tara-oceans-polar-circle-leg-06-ilulissat-que | 348 | 21 | 41 | 23 | not recorded |
| ecotaxa-3320-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 290 | 13 | 29 | 15 | not recorded |
| ecotaxa-21068-tp-m1-2026-ifcb | 290 | 0 | 0 | 15 | not recorded |
| ecotaxa-3325-ifcb-tara-oceans-polar-circle-leg-06-ilulissat-que | 192 | 8 | 18 | 19 | not recorded |
| ecotaxa-3339-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 179 | 7 | 9 | 12 | not recorded |
| ecotaxa-3307-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 155 | 5 | 33 | 14 | not recorded |
| ecotaxa-3293-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 156 | 0 | 0 | 5 | not recorded |
| ecotaxa-2800-spurs2-ifcb-ctd | 80 | 20 | 16 | 16 | not recorded |
| ecotaxa-16715-cbsmea | 105 | 8 | 0 | 8 | not recorded |
| ecotaxa-2248-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 47 | 55 | 0 | 7 | not recorded |
| ecotaxa-14232-ifcb-tara-europa-leg-1 | 78 | 7 | 16 | 2 | not recorded |
| ecotaxa-16975-ifcb-tara-europa-leg-2 | 63 | 4 | 5 | 4 | not recorded |
| ecotaxa-639-ifcb-naames03-niskin | 0 | 42 | 0 | 8 | not recorded |
| ecotaxa-3147-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 20 | 0 | 20 | 7 | not recorded |
| ecotaxa-3308-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 20 | 0 | 0 | 6 | not recorded |
| ecotaxa-3322-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 18 | 0 | 1 | 7 | not recorded |
| ecotaxa-3337-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 17 | 1 | 1 | 6 | not recorded |
| ecotaxa-3292-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 17 | 0 | 0 | 9 | not recorded |
| ecotaxa-3301-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 17 | 0 | 0 | 9 | not recorded |
| ecotaxa-3331-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 12 | 0 | 0 | 1 | not recorded |
| ecotaxa-3340-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 8 | 0 | 0 | 2 | not recorded |
| ecotaxa-3306-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 7 | 0 | 0 | 3 | not recorded |
| ecotaxa-3312-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 6 | 0 | 0 | 1 | not recorded |
| ecotaxa-3323-ifcb-tara-oceans-polar-circle-leg-06-ilulissat-que | 6 | 0 | 0 | 4 | not recorded |
| ecotaxa-1284-ifcb-exports-towfish | 5 | 0 | 0 | 1 | not recorded |
| ecotaxa-3296-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 3 | 1 | 0 | 3 | not recorded |
| ecotaxa-3300-ifcb-tara-oceans-polar-circle-leg-01-lorient-troms | 4 | 0 | 0 | 1 | not recorded |
| ecotaxa-3332-ifcb-tara-oceans-polar-circle-leg-03-dudinka-pevek | 1 | 0 | 3 | 2 | not recorded |
| ecotaxa-3342-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 3 | 0 | 0 | 3 | not recorded |
| ecotaxa-3341-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 3 | 0 | 0 | 1 | not recorded |
| ecotaxa-3289-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3305-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3311-ifcb-tara-oceans-polar-circle-leg-02-murmansk-dudi | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3345-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3338-ifcb-tara-oceans-polar-circle-leg-04-pevek-tuktoya | 1 | 0 | 0 | 1 | not recorded |
| ecotaxa-3344-ifcb-tara-oceans-polar-circle-leg-05-tuktoyaktuk-i | 1 | 0 | 0 | 1 | not recorded |
| **All 108** | **965,396** | **140,341** | **111,705** | 134 | |

## Changes from version 2

| | Version 2 | Version 3 |
|---|---|---|
| Held out | Four collection groups (51 sets), to measure performance on new collections | Nothing |
| Classes | 110, with at least 1,000 training images each | 134, with at least 500: 30 added, 6 merged into others |
| Training images | 884,569 | 965,396 |
| Training | EfficientNet-B0, 3 hours, 240,216 steps | The same: 240,811 steps |
