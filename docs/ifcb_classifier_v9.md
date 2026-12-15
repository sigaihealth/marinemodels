# SIG.AI IFCB Classifier v9.1: model card and results

Version 9.1.0, 7 December 2026. [Model card on ocean.sig.ai](https://ocean.sig.ai/ifcb-classifier.html)

The SIG.AI IFCB Classifier identifies single Imaging FlowCytobot (IFCB) images. It names phytoplankton and microzooplankton at genus level where it can, and otherwise a higher group, detritus or an imaging artifact. Version 9.1 has 168 classes. Besides its five likeliest classes, it gives one answer: the most specific class or WoRMS group it is at least 70% sure of, so a cell it cannot tell apart from its relatives is named at the level it can, for example "centric diatom" rather than a guessed genus.

**Access.** Anyone can classify an image with the [hosted trial](https://ocean.sig.ai/ifcb-classifier.html#try), which runs on SIG.AI's server, and research agents can call the same service through the SIG.AI Ocean MCP server's `classify_ifcb` tool. SIG.AI keeps images people send to the trial, with their agreement ([data and privacy](https://ocean.sig.ai/data-and-privacy.html#uploads)). The weights are not public. Researchers can request the current model by email to [ocean@sig.ai](mailto:ocean@sig.ai). Please give your name, institution and intended use. Academic use is free with citation and credit to SIG.AI. Commercial use needs an agreement with SIG.AI. See the [license](../LICENSE) and [how to cite](../CITATION.cff).

Version 9 replaces version 7. It keeps version 7's backbone, augmentation, loss and answers. Two things changed. First, collection stamps are removed: some EcoTaxa projects draw a "10 µm" scale bar inside every image, and two compilations put white padding around every image. Version 9 paints the bar out and trims the padding, both in training and when it answers. Second, some labels were revised, which adds two classes. On images without a drawn bar it is wrong less often than version 7. See [Changes in version 9](#changes-in-version-9). Version 8 was internal and was not published. Version 7's card is [ifcb_classifier_v7.md](ifcb_classifier_v7.md).

Version 9.1 is version 9 retrained with five names corrected. Three diatoms that version 9 learned under two class names each now have one class each: *Dactyliosolen fragilissimus*, *D. blavyanus* and *D. mediterraneus*. *Binuclearia* is renamed *Planctonema*, and labels reading "Katodinium or Torodinium" count as Dinophyceae. Version 9.1 scores the same as version 9. See [Changes in version 9.1](#changes-in-version-91).

Version 9.1.1, from 8 December 2026, raises the threshold for the one answer from 0.7 to 0.75; the model is unchanged. See [Changes in version 9.1.1](#changes-in-version-911).

## Summary

- **On new samples from its training collections, version 9.1's accuracy is 0.939**, the same as version 9's on the same images. That is 113,302 test images; top-5 accuracy is 0.996 and macro-F1 0.920. At the 0.75 threshold its answers were wrong 2.0% of the time (2.3% at the earlier 0.7).
- **On a collection it has not seen, expect about 84% top class exact and about 6% wrong answers.** Trained the same way with 8 collections held out, the top class matched the expert on 0.838 of their images (64,454) and the answer was wrong 6.1% of the time at the 0.75 threshold (6.7% at 0.7). Version 7's recipe, on the same images with the drawn bars painted out, scored 0.762 and was wrong 10.5% of the time at 0.7.
- **Version 7's published numbers were measured on images that still had the bars.** So on images without a drawn bar, version 7 was wrong more often than its published 6.5% suggested. Expect fewer wrong answers on images without a drawn bar, such as images straight from an instrument.
- **On a ninth collection, UCSC's, which no model trained on,** the same recipe gave a wrong top class 17.6% of the time against version 7's 18.7% (−1.1 points, 95% interval −1.4 to −0.8). Exact matches were level.
- **Drawn bars are painted out and white padding is trimmed.** The service reports `scale_bar_painted_out` and `white_padding_trimmed` with each answer, next to `scale_bar_strip_removed`.

## Model

| | |
|---|---|
| Architecture | ConvNeXt-Tiny (torchvision), fine-tuned from ImageNet weights; 27.9 million parameters |
| Input | One grayscale IFCB region of interest. First, a scale-bar strip along the bottom edge, and the padding beside it, is cut off if there is one. Then white padding around the image is trimmed, and a scale bar drawn inside the image is painted out with its label, in the local background gray with matching noise. The cell is then centered on a 192 × 192 canvas filled with the median gray of its border. A cell smaller than the canvas keeps its own pixel scale, since size tells many taxa apart; a larger one is scaled down to fit. |
| Strip rule | As in version 7: a strip is a band of at least 6 rows along the bottom edge, at most 40% of the image's height, that is almost wholly white (gray 245 or more) or black (16 or less) apart from a thin scale bar and its label. |
| Bar and padding rule | After any strip is cut, white padding is trimmed. A drawn bar is a band of 2 to 6 rows of pure black, 30 to 60 pixels long, in an image with few other pure-black pixels; it and its label are painted out. The rules are recorded in the release record and applied the same way in training and in the hosted service. On 4,500 real images (1,500 with bars, 1,500 from the two padded compilations and 1,500 others) the service's frames matched training's exactly. |
| Output | Probabilities over 168 classes. The hosted service averages them over the image's 8 flips and quarter turns, sums them up the WoRMS class tree, and gives as its answer the deepest class or group whose sum reaches 0.7. |
| Training | 980,031 images from all 108 collections, with no collection held out; at most 20,000 per class. 3 hours on one NVIDIA L40S, batches of 128 images with gradients accumulated over 2 batches, learning rate 1e-4. Strong augmentation: flips, quarter turns, magnification by up to ±15%, blur on 30% of images, gamma 0.8 to 1.25, noise, and contrast and brightness changes. Within each class, a collection with n images is drawn in proportion to √n. For an image labeled with a group class, such as "centric diatom, unidentified", half of its loss credits any class inside that group (15 of the 17 group classes; Chaetoceros and "green flagellate, unidentified" keep plain targets). The checkpoint with the best validation macro-F1 (0.909, step 140,754) was kept. Version 9's was 0.922 with the old class names; on the test images the two versions score the same. |
| Files, on request | ONNX model (111.9 MB, input normalization included; it matched PyTorch's top class on all 4,096 check images); PyTorch checkpoint; class list; class tree; release record with the strip, padding and bar rules and SHA-256 checksums |
| Serving cost | 36 ms per image for one view and 285 ms for 8 views, on 2 CPU threads (measured for version 5.1, which has the same network) |

## Training data

The images come from the same 108 IFCB collections as version 7; see [version 5.1's card](ifcb_classifier_v5.md#training-data) for how labels were matched to WoRMS, how duplicates were removed and how the splits were made. In the release selection, 980,031 images train and 113,302 test.

**Label revision.** An AI review of label names and images, not a human taxonomist, revised four groups of labels. No image was given a new species.

- Labels naming only the family Gymnodiniaceae (12,538 images in the development selection) had been merged into the genus *Gymnodinium*. They now form a group class, Gymnodiniaceae, which holds *Akashiwo*, *Gymnodinium*, *Margalefidinium* and *Torodinium*, as in WoRMS.
- Labels naming only the genus *Dictyocha* became Dictyochales (*Dictyocha* or *Octactis*), because WoRMS treats *Dictyocha speculum* as *Octactis speculum*.
- "unknown small dino" moved from "artefact or unclear" to Dinophyceae.
- Setae, empty frustules, moults and fragments moved from detritus to a new class, "organism fragment", under non-living.

Version 9 has 165 classes (version 7: 163) and 16 group classes in the WoRMS class tree. The revision alone neither helped nor hurt the headline scores: against the same recipe on the old labels, the test score changed by −0.1 points (95% interval −0.3 to 0.0).

**Names corrected in version 9.1.** We checked these names against WoRMS, regional floras and the literature. WoRMS marks the diatom names involved as unassessed and points to their oldest names, so it could not decide them. 10,960 images in the release selection changed class. No image was given a new species.

- *Dactyliosolen fragilissimus* (Bergon) Hasle 1996, the name used by the SMHI plankton checklist and the Australian marine diatom flora. Labels *Rhizosolenia fragilissima* and *D. fragilissimus*, which version 9 trained under *Rhizosolenia* and *Dactyliosolen*, now form one class.
- *Dactyliosolen blavyanus* (H.Peragallo) Hasle 1975. Labels *Guinardia blavyana* and *D. blavyanus*, previously under *Guinardia* and *Dactyliosolen*, now form one class.
- *Dactyliosolen mediterraneus*. Labels *Lauderia mediterranea* and *Leptocylindrus mediterraneus*, previously under *Lauderia* and *Leptocylindrus*, now form one class. The name follows Gómez, Simão, Utz and Lopes (2016, *Phycologia* 55: 265–273), whose SSU rDNA tree placed the species beside *D. blavyanus* and far from *Leptocylindrus*. It rests on that one study, and WoRMS still lists the species as *Lauderia mediterranea*.
- Labels naming only *Dactyliosolen* now form a group class above the three species, so the model is never forced to name a species for them.
- Labels reading "Katodinium or Torodinium" moved from the *Katodinium* class to Dinophyceae, the nearest group that holds both genera.
- *Binuclearia* is renamed *Planctonema*: these images are *Planctonema lauterbornii*, accepted in WoRMS. The class holds the same images.

Version 9.1 has 168 classes and 17 group classes.

**Drawn scale bars and white padding.** 299,274 images in the release selection carry a drawn bar. Some EcoTaxa projects draw a "10 µm" bar inside every image, and two compilations, the Womack et al. benchmark compilation and Arctic HABs 2022, put white padding around every image. Left in, a bar or padding tells the model which collection an image came from, and the model can learn it as a sign of that collection's common classes.

**Licenses.** Each collection keeps its own terms; [version 7's card](ifcb_classifier_v7.md#collections) lists every collection. Checked 15 December 2026, for the 980,031 training images:

| Terms | Training images | Share |
|---|---:|---:|
| CC BY 4.0 or MIT | 265,146 | 27% |
| CC BY-NC 4.0 (8 EcoTaxa projects) | 172,915 | 18% |
| None stated (88 EcoTaxa projects) | 541,970 | 55% |

Two compilations count as open here, because the training images taken from them are WHOI's, which WHOI publishes under the MIT License. Check the source terms before any commercial use.

## Results

### Test: new samples from the training collections

| Images | Accuracy | Top-5 accuracy | Macro-F1 |
|---:|---:|---:|---:|
| 113,302 | **0.939** | 0.996 | 0.920 |

At the 0.75 threshold, answers were wrong 2.0% of the time, against 2.3% at the 0.7 threshold used until version 9.1.1. Test images are capped at 2,500 per class. So rare classes count far more than they would in a real sample, and accuracy on a real sample depends on which classes are common in it.

On the same 113,302 images, version 9 also scored 0.939 and its answers were also wrong 2.3% of the time at 0.7, so the renaming did not change the overall scores. On the 878 test images whose class changed, version 9.1 was right 0.947 of the time, against 0.936 for version 9 on their old classes. No class with 100 or more test images moved by more than 5 points, about the variation between two training runs of the same recipe.

### What to expect on a new collection

The release model trained on all 108 collections. To measure performance on a collection it has never seen, the same recipe was trained with 8 collections held out, along with every image from the same IFCB samples, and compared with version 7's recipe trained on the same data. The held-out collections are those in version 7's card. All scores here are on clean frames, with drawn bars painted out. "Answer wrong" is the service's group answer at 0.7, the threshold until version 9.1.1, with the 8 flips and turns averaged. At the current 0.75, version 9's two rows below read 2.0% and 6.1%.

| Images | Recipe | Top class exact | Answer wrong |
|---|---|---:|---:|
| Test: new samples from the training collections (110,967) | Version 9 | 0.940 | 2.3% |
| 8 held-out collections (64,454) | Version 7 | 0.762 | 10.5% |
| 8 held-out collections (64,454) | Version 9 | **0.838** | **6.7%** |

**A second seed.** Trained again with another random seed, the recipe scored 0.941 on test and 0.838 on the held-out collections, where its answers were wrong 6.5% of the time.

**Version 7's published numbers.** Version 7's card gave 0.843 and 6.5% wrong answers for its recipe on these collections. Those were measured on images that still had their drawn bars. With the bars painted out, the same recipe scored 0.762 and was wrong 10.5% of the time. So on images without a drawn bar, version 7 was wrong more often than its published numbers suggested.

**Why the bars matter.** Our root-cause review found that version 7 used the drawn bar as a sign of which collection an image came from. Painting the bar out of 49,476 test and held-out images changed a third of the answers of version 7's recipe.

**Did the painted patch become a new stamp?** No. Painting a bar-sized patch of plain background into 7,700 images that never had a bar changed 0.43% of version 9's recipe's answers (a control model: 0.18%). Pasting a real bar into images changed 13.7% of version 7's recipe's answers. This check covers the 64% of images with plain background room for a patch.

**A ninth collection, scored after training.** UCSC's IFCB collection was in no model's training and has no drawn bars. We scored up to 500 images per class in 48 of our classes (23,637 images).

| Model | Top class exact | Top class wrong | Answer wrong |
|---|---:|---:|---:|
| Version 7 (the released model) | 0.703 | 18.7% | 12.3% |
| Version 9's recipe, 8 collections held out | 0.704 | 17.6% | 11.8% |

Version 9's recipe gave a wrong top class 1.1 points less often (95% interval −1.4 to −0.8); exact matches were level (+0.1, −0.3 to +0.4). Version 7's card scored UCSC on 44 classes (21,637 images), so its numbers differ from these.

### Class notes

On the test images of the run with 8 collections held out:

- *Gymnodinium* scored 0.983. It scored 0.957 when half of its images were family-only labels.
- The new Gymnodiniaceae group scored 0.943.
- Dictyochales scored about 0.96. Version 7's recipe scored 0.163 on it once the bars were painted out; it leaned on the bar more than any other class.
- "organism fragment" is hard: 0.55 on test images and 0.48 on the held-out collections.
- Images with labels about image quality, such as blurry images or several organisms in one image (2,378 test images), score about 20 points lower than the rest.

In version 9.1's test images, *Dactyliosolen fragilissimus* (609 images) scored 0.926, *D. blavyanus* (130) 0.992, *D. mediterraneus* (110) 0.991 and *Planctonema* (29) 1.000. *Rhizosolenia*, *Guinardia* and *Lauderia*, which no longer share their cells with *Dactyliosolen*, scored as well as in version 9 or better.

### Group answers

Each answer is scored against the expert label as exact (the labeled class), coarser (a group that holds the labeled class), finer (a class inside a group label) or wrong. "Answer wrong" counts only the last. A group answer such as "centric diatom" instead of a guessed genus is still right.

## Limitations

- **Unseen collections.** Expect about 84% top class exact and about 7% wrong answers on a collection the model has not seen. On UCSC's collection, scored with every class counted equally, the top class was exact 0.70 of the time. Validate it on labeled images from your own instrument.
- **Naming depth.** Labs differ in how far they name cells: one names Thalassiosira where another writes "centric diatom". On a collection whose experts name more or less specifically than the training collections, exact matches fall even when answers are not wrong.
- **Marks on the image.** Only a strip along the bottom edge, white padding, and a pure-black bar 2 to 6 rows thick and 30 to 60 pixels long with its label are removed. Text burned into the image, other bars and strips along other edges are left as they are. The check that the painted patch is not a new stamp covered the 64% of images with plain background room for one.
- **Revised labels.** The label revision was an AI review of label names and images, not a human taxonomist's.
- **A name from one study.** *Dactyliosolen mediterraneus* follows one molecular study; WoRMS lists the species as *Lauderia mediterranea*.
- **Hard classes and images.** "organism fragment" scores about 0.5. Images of poor quality, such as blurry ones, score about 20 points lower than the rest.
- **Broad answers.** An unsure answer can be very broad, such as "unidentified organism". Read the five suggestions too.
- **Few test images.** Scores are unreliable for classes with few test images.
- **One-collection classes.** Some classes come from a single collection. These may have learned that collection's imaging as much as the organism.
- **Expert review.** A classifier can assign an unfamiliar organism to a familiar class with high confidence. Treat its output as suggestions for expert review, and validate it on labeled images from your own instrument before using counts.

## All 168 classes

Acanthoica, Actinocyclus, Akashiwo, Alexandrium, Amoeba, Amphidinium, Amylax, Apedinella, Aphanizomenon, Aphanothece, Apocalathium, artefact or unclear, Asterionella, Asterionellopsis, Asteromphalus, Attheya, Bacillaria, Bacteriastrum, Bacterosira, Balanion, bead, bubble, Calciopappus, Calciosolenia, centric diatom, unidentified, Cerataulina, Chaetoceros, Chaetoceros resting spore, Chloroplast, Choanoflagellatea, Chroococcales, Chroococcus, Chrysochromulina, Chrysotila, Ciliophora, Climacocylis, Coccolithophyceae, Corethron, Corymbellus, Coscinodiscus, Cryptophyceae, Cyclotella, Cylindrotheca, Cymatosiraceae, Cymbomonas, cyst, Dactyliosolen, Dactyliosolen blavyanus, Dactyliosolen fragilissimus, Dactyliosolen mediterraneus, Delphineis, detritus, diatom, unidentified, Diatoma, Dictyocha, Dictyochales, Dinobryon, Dinophyceae, Dinophysis, Diploneis, Ditylum, Dolichospermum/Anabaenopsis, Dunaliella, Entomoneis, Ephemera, Eucampia, Euglena, Euglenida, Euplotes, Eutintinnus, Eutreptiella, fiber, Fragilariopsis, Gephyrocapsa, Gonyaulax, green flagellate, unidentified, Guinardia, Gymnodiniaceae, Gymnodinium, Gyrodinium, Halosphaera, Haptophyta, Haslea, Hemiaulus, Heterocapsa, Heterocyte, Heterosigma, Karenia, Katablepharis, Katodinium, Kryptoperidinium, Laboea, Lauderia, Leptocylindrus, Levanderina, Licmophora, Lingulaulax, Lithodesmium, Margalefidinium, Melosira, Membraneis, Meringosphaera, Mesodinium, Meuniera, Monoraphidium, Nanoneis, Navicula, Nephroselmis, Nitzschia, Nodularia, Octactis, Odontella, Oocystis, Ophiaster, organism fragment, Oscillatoriales, other non-living, Oxytoxum, Paralia, Paratontonia, Pauliella, pennate diatom, unidentified, Peridiniella, Phaeocystis, Plagiogrammopsis, Plagiolemma, Planctonema, Pleuronema, Pleurosigma, Polykrikos, Proboscia, Prorocentrum, Proterythropsis, Protoceratium, Protoperidinium, Pseudo-nitzschia, Pseudochattonella, Pseudopedinella, Pseudosolenia, Pterosperma, Pyramimonas, Raphidophyceae, Rhabdosphaera, Rhizaria, Rhizosolenia, Scenedesmus, Scrippsiella, Skeletonema, small flagellate, small unicells, Snowella/Woronichinia, Stenosemella, Stephanopyxis, Strombidium, Syracosphaera, Tenuicylindrus, Tetraselmis, Thalassionema, Thalassiosira, Tiarina, Tintinnina, Tintinnopsis, Tontonia, Torodinium, Trieres, Tripos, Warnowia, zooplankton

## Collections

We thank the teams who collected, labeled and shared these IFCB images. Version 9 trains on the same 108 IFCB collections as version 7. [Version 7's card](ifcb_classifier_v7.md#collections) lists each collection, its images in version 7's selection and its terms; `ecotaxa-N` is [EcoTaxa](https://ecotaxa.obs-vlfr.fr/) project N.

## Changes in version 9.1.1

Version 9.1.1 replaces 9.1.0 on 8 December 2026.

- **What is the same:** the model and its weights, the 168 classes, the frames and the 8-view averaging. Only the one answer changes.
- **Threshold raised from 0.7 to 0.75.** The answer names the most specific class or WoRMS group whose summed probability reaches 0.75. More uncertain cells are named at a broader level, and fewer answers are wrong.

| Images | Threshold | Exact | Broader than the label | Answer wrong | Answers naming a class |
|---|---:|---:|---:|---:|---:|
| Test: version 9.1 on new samples from its training collections (113,302) | 0.7 | 0.915 | 5.3% | 2.3% | 96.2% |
| | **0.75** | 0.906 | 6.5% | **2.0%** | 95.3% |
| 8 held-out collections: version 9's recipe trained without them (64,454) | 0.7 | 0.804 | 9.9% | 6.7% | 93.4% |
| | **0.75** | 0.796 | 11.5% | **6.1%** | 92.2% |

- **A separate line for an image-quality label.** "Artefact or unclear" mostly marks a blurry or out-of-focus image, and on some collections a frame with several objects or a fiber; it says how good the image is, not what is in it. Leaving those labels out, answers at 0.75 were wrong 1.6% of the time on the test images and 5.3% on the 8 held-out collections. We now report this line next to the overall one.
- **Why:** on collections the model has not seen, raising the threshold cut wrong answers more than any training change we tested in December. A run with weight averaging and its checkpoint chosen on four set-aside collections reached about the same wrong-answer rate at 0.7, but it did so mostly by being less confident, and it lost accuracy on the training collections.

## Changes in version 9.1

Version 9.1.0 replaces 9.0.0 on 7 December 2026.

- **What is the same:** the images and their frames, the recipe, the 8-view averaging, the 0.7 threshold and the service.
- **Names corrected.** *Dactyliosolen fragilissimus*, *D. blavyanus* and *D. mediterraneus* each get one class instead of being split across two genera; genus-only *Dactyliosolen* becomes a group; "Katodinium or Torodinium" labels move to Dinophyceae; *Binuclearia* is renamed *Planctonema*: 168 classes in all. See [Names corrected in version 9.1](#training-data).
- **Scores:** test accuracy 0.939 for both versions on the same 113,302 images, and answers wrong 2.3% for both.

## Changes in version 9

Version 9.0.0 replaces 7.0.0.

- **What is the same:** the 108 collections, the ConvNeXt-Tiny backbone, the augmentation, the collection balancing, the loss for group labels, the 8-view averaging, the 0.7 threshold and the cut for bottom strips.
- **Collection stamps removed.** Version 9 paints out a scale bar drawn inside the image, with its label, and trims white padding, in training and in the hosted service alike. The reply's `scale_bar_painted_out` and `white_padding_trimmed` say whether it did.
- **Labels revised.** Gymnodiniaceae became a group class, *Dictyocha* labels became Dictyochales, "unknown small dino" moved to Dinophyceae, and organism fragments got their own class: 165 classes in all.
- **Why:** version 7 used the drawn bar as a sign of which collection an image came from. On the 8 collections held out from training, with the bars painted out, the top class matched the expert on 0.838 of images against 0.762 for version 7's recipe, and wrong answers fell from 10.5% to 6.7%. On UCSC's collection, wrong top classes fell by 1.1 points (95% interval −1.4 to −0.8).

## Changes in version 7

Version 7.0.0 replaced 5.1.0 on 3 December 2026. It cut off a scale-bar strip along the bottom edge before classifying. See [version 7's card](ifcb_classifier_v7.md#changes-in-version-7).

## Changes from version 3

| | Version 3 | Version 9.1 |
|---|---|---|
| Architecture | EfficientNet-B0, 4.18 million parameters | ConvNeXt-Tiny, 27.9 million parameters |
| Classes | 134, with at least 500 training images each | 168, with at least 100 (from at least 3 collections when under 500) |
| Training images | 965,396 | 980,031 |
| Input | The image as given | Any scale-bar strip along the bottom edge cut off, white padding trimmed and any drawn scale bar painted out first |
| Augmentation | Flips, quarter turns, small contrast and brightness changes | Also magnification, blur, gamma, noise and stronger contrast and brightness changes; collection balancing within each class |
| Answer | Five classes | Five classes averaged over 8 views, plus one class or group answer at 0.75 |
| Test accuracy | 0.948 on 111,705 images | 0.939 on 113,302 images (different test images and classes) |
| Unseen collections | About 70% (version 2's held-out groups) | 0.838 on 8 held-out collections (version 9's recipe, bars painted out) |
| ONNX file | 16.7 MB | 111.9 MB |
