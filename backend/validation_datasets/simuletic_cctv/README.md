---
license: cc-by-nc-4.0
size_categories:
- n<1K
configs:
- config_name: default
  data_files:
  - split: train
    path: images/train/*.jpg
  - split: validation
    path: images/val/*.jpg
language:
- en
pretty_name: 'Construction PPE Compliance Detection Dataset (CCTV, YOLO + COCO): free
  sample'
tags:
- synthetic
- cctv
- security-camera
- surveillance
- computer-vision
- object-detection
- yolo
- coco
- ppe-detection
- hard-hat-detection
- safety-vest-detection
- construction
- construction-safety
- workplace-safety
- personal-protective-equipment
task_categories:
- object-detection
---

# Construction PPE Compliance Detection Dataset (CCTV, YOLO + COCO): free 200-image sample

![Six synthetic CCTV images of workers on construction sites, in warehouses and workshops, 4 by day and 2 in night infrared, with YOLO boxes: green for PPE worn correctly, red and orange for violations (hard hat worn wrongly or held, no hard hat, vest open or at the waist, no hi-vis vest, bare hands)](assets/hero_grid.jpg)

This **PPE detection dataset** labels compliance, not just presence: 200 synthetic CCTV images of workers whose hard hats, hi-vis vests and gloves are worn correctly, worn wrongly (hat held or set down, strap loose, worn backwards; vest open or tied around the waist) or missing (cap, beanie or bare head; orange clothing that is not hi-vis; bare hands), with YOLO and COCO boxes in 9 classes, seen from fixed cameras on construction sites, in warehouses and in workshops. The full dataset has 1,000 images with the same classes and layout. Made by [Simuletic](https://simuletic.com/?utm_source=huggingface&utm_medium=referral&utm_campaign=cctv-ppe-compliance-detection-dataset), a Swedish company that has built synthetic CCTV datasets for computer vision since 2023.

**[Get the full dataset](https://simuletic.com/datasets/cctv-ppe-compliance-detection-dataset?utm_source=huggingface&utm_medium=referral&utm_campaign=cctv-ppe-compliance-detection-dataset)** · Free sample licence: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). This free sample is also on [Kaggle](https://www.kaggle.com/datasets/simuletic/cctv-ppe-compliance-detection-dataset) and [GitHub](https://github.com/Simuletic/cctv-ppe-compliance-detection-dataset).

## Facts

| | Free sample (this repo) | [Full dataset](https://simuletic.com/datasets/cctv-ppe-compliance-detection-dataset?utm_source=huggingface&utm_medium=referral&utm_campaign=cctv-ppe-compliance-detection-dataset) |
|---|---|---|
| Images | 200 JPEG (162 train / 38 val) | 1,000 |
| Classes | 9: `person`, `hardhat`, `hardhat_wrong`, `no_hardhat`, `vest`, `vest_wrong`, `no_vest`, `gloves`, `no_gloves` | same |
| Boxes | 2012 (429 person) | same label rules |
| Violations | 150 images with at least one, 50 fully compliant | same mix of cases |
| Night infrared | 46 images | included |
| Resolution | 1672×941 px | same |
| Labels | YOLO + COCO | YOLO + COCO, dataset card |
| Licence | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) | one-time: research $149 / commercial $590 per 1,000 images |

**Violation types** (green = PPE worn correctly, red and orange = violation):

![Four synthetic CCTV crops, one per violation type: hard hat held in the hand; beanie, no hard hat; vest tied around the waist; orange top, not hi-vis. Violation boxes in red and orange, compliant PPE in green](assets/violation_types.jpg)

## What's in the images

Workers on construction sites, in warehouses and logistics yards and on factory floors, seen from fixed CCTV cameras mounted high on poles, walls and ceilings, by day, under floodlights, under fluorescent light, in rain and in night infrared (46 of 200 images). 150 images show at least one PPE violation; 50 show only compliant workers. The labels say whether PPE is worn correctly, not only whether it is present: a hard hat held in the hand or left on a surface, a cap or beanie instead of a hard hat, a vest worn open or tied around the waist, and orange clothing that is not hi-vis are all their own cases.

## Classes and boxes

| Class | YOLO id | Boxes in sample | What is boxed |
|---|---|---|---|
| `person` | 0 | 429 | every worker whose head and torso are visible |
| `hardhat` | 1 | 337 | hard hat worn correctly; box on the hat |
| `hardhat_wrong` | 2 | 44 | hard hat worn wrongly (chin strap loose, worn backwards) or not worn (held in the hand, left on a surface); box on the hat |
| `no_hardhat` | 3 | 68 | head with no hard hat: bare head, baseball cap, beanie or hood; box on the head |
| `vest` | 4 | 373 | hi-vis vest worn closed |
| `vest_wrong` | 5 | 27 | hi-vis vest worn open, or tied around the waist (then boxed at the waist) |
| `no_vest` | 6 | 29 | torso with no hi-vis vest, including orange or yellow clothing with no reflective stripes; box on the torso |
| `gloves` | 7 | 469 | gloved hand (only on workers at least about 20% of the image height) |
| `no_gloves` | 8 | 236 | bare hand (same size rule) |

A held or set-down hat gets `hardhat_wrong` on the hat and `no_hardhat` on the bare head. Hands are labelled only on workers at least about 20% of the image height.

## Label format and folder layout

```text
data.yaml                        # Ultralytics config: class names and splits
images/train/  images/val/       # JPEG
labels/train/  labels/val/       # one YOLO .txt per image
annotations/instances_train.json # COCO
annotations/instances_val.json
```

Each label line is `class_id x_center y_center width height`, normalised to 0–1.

## Quick start (Ultralytics YOLO)

```python
from ultralytics import YOLO

model = YOLO("yolo11n.pt")
model.train(data="data.yaml", epochs=30, imgsz=960)
```

Hands and hat straps are small at CCTV distance, so train at `imgsz` 960 or higher if you can.

## Use cases

- PPE compliance monitoring on construction-site, warehouse and factory CCTV
- Hard hat and hi-vis vest detection that also flags wrong use (held hats, open vests, caps instead of hard hats)
- Testing false alarms on orange or yellow workwear that is not hi-vis
- Pre-training before fine-tuning on your own site cameras

## Full dataset and prices

The full **[CCTV PPE Compliance Detection Dataset](https://simuletic.com/datasets/cctv-ppe-compliance-detection-dataset?utm_source=huggingface&utm_medium=referral&utm_campaign=cctv-ppe-compliance-detection-dataset)** has 1,000 images, YOLO + COCO, 9 classes: person, hardhat, hardhat_wrong, no_hardhat, vest, vest_wrong, no_vest, gloves, no_gloves. Every licence is a one-time payment, perpetual, for one organisation; you get a download link within five working days (card or invoice). Research covers students and non-commercial work and is available for 1,000 images only; packs of 5,000 images and more are sold with the commercial licence, which lets you train models and ship them in products.

| | Research | Commercial |
|---|---|---|
| 1,000 images | $149 | $590 |
| 5,000-image pack | not offered | $2,400 |
| 10,000-image pack | not offered | $4,500 |
| 20,000-image pack | not offered | $8,500 |

Packs are the same dataset at larger size, with the same labels and split, under the commercial licence. 50,000+ images, video datasets and enterprise agreements (from $10,000) are quoted. Other scenes, camera angles or classes: [custom data](https://simuletic.com/custom-data?utm_source=huggingface&utm_medium=referral&utm_campaign=cctv-ppe-compliance-detection-dataset) or contact@simuletic.com.

## How the images were made

The images are fully synthetic (computer-generated) by [Simuletic](https://simuletic.com/?utm_source=huggingface&utm_medium=referral&utm_campaign=cctv-ppe-compliance-detection-dataset): no real people, places or incidents are depicted, so there are no privacy or consent issues. Each image was generated to a scene and camera specification (site type, camera height and angle, lighting, distance, which PPE each worker wears and how), labelled automatically, checked by a vision-language model and reviewed by eye.

**Limitations.** Synthetic images do not cover every camera, lens, compression artefact or scene you will meet in deployment. Validate on your own footage, and for production combine synthetic and real data. Chin-strap and backwards-hat states can be hard to see on small workers. Safety glasses and masks are not labelled in this version. Hands of workers smaller than about 20% of the image height are not labelled. Labels are automatic plus a vision-language-model check plus visual review, so expect some loose or missed boxes. No model has been trained or benchmarked on this dataset yet, so we make no accuracy claims.

## More synthetic datasets from Simuletic

- [CCTV Weapon Detection Dataset](https://huggingface.co/datasets/Simuletic/cctv-weapon-dataset)
- [CCTV Knife Detection Dataset](https://huggingface.co/datasets/Simuletic/cctv-knife-detection-dataset)
- [CCTV Fall & Incident Detection Dataset](https://huggingface.co/datasets/Simuletic/CCTV_Incident_Dataset_Fall_Lying_Down_Detection)
- [CCTV Smoke & Fire Emergency Detection Dataset](https://huggingface.co/datasets/Simuletic/CCTV-Smoke-Fire-Emergency-Detection-Dataset)
- All datasets: [simuletic.com/datasets](https://simuletic.com/datasets?utm_source=huggingface&utm_medium=referral&utm_campaign=cctv-ppe-compliance-detection-dataset) · [Hugging Face](https://huggingface.co/Simuletic) · [Kaggle](https://www.kaggle.com/simuletic) · [GitHub](https://github.com/Simuletic)

## Licence

This free sample is licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): you may share and adapt it for non-commercial purposes, as long as you credit Simuletic. The full dataset is sold under a separate one-time research or commercial licence; it is not redistributed.

## Citation

```bibtex
@misc{simuletic_ppe_2026,
  author       = {{Simuletic}},
  title        = {CCTV PPE Compliance Detection Dataset},
  year         = {2026},
  publisher    = {Simuletic},
  howpublished = {\url{https://huggingface.co/datasets/Simuletic/cctv-ppe-compliance-detection-dataset}},
  note         = {Free sample. Full dataset: \url{https://simuletic.com/datasets/cctv-ppe-compliance-detection-dataset}}
}
```

Questions or feedback: contact@simuletic.com
