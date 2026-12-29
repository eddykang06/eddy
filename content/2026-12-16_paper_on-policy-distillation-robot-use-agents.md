---
source: paper
id: "eddykang.com/images/robot-distillation.pdf"
url: "https://eddykang.com/images/robot-distillation.pdf"
created_at: "2026-12-16T04:36:43Z"
type: paper
title: On-Policy Distillation for Robot-Use Agents
---

# On-Policy Distillation for Robot-Use Agents

Authors as listed on eddykang.com/research: **Eddy Kang**\*, Eric Ge\*, Sophie
Zeng\*, Jennie Pan\*. The paper PDF and project page list Eric Ge first.
\* Equal contribution.

CS 2420: Computing at Scale final project, Harvard, 2026.

[Paper](https://eddykang.com/images/robot-distillation.pdf) /
[Project page](https://eddykang.com/robot-distillation/) /
[Code](https://github.com/ericjkge/robot-distillation)

## Abstract

Robot-use agents are vision-language models that reason in text and then
directly output the robot's next end effector coordinates. This reasoning makes
them slow, yet reasoning less sharply reduces their success. We ask whether a
smaller model can keep most of a reasoning robot policy's success at a fraction
of its cost. We distill PEAR, a 27B robot-use agent trained with reinforcement
learning, into a 9B student with supervised fine-tuning followed by on-policy
distillation, in which the teacher scores every token of the student's own
episodes. On LIBERO, on-policy distillation significantly improves on
supervised fine-tuning, and the student decodes 1.6× faster than the teacher.
However, we find that the distilled student sometimes degenerates into loops,
repeating the same reasoning until its token budget runs out. A simple
inference-time thinking cap bounds the cost of each loop, keeping the student
at 84% of the teacher's success and making it faster per episode. Our results
show that distillation can make reasoning robot policies substantially cheaper
to run.

## Conclusion

We distilled a 27B robot-use agent into a 9B student that decodes 1.6× faster
than the teacher and, with the thinking cap, keeps 84% of its success on
LIBERO. Our training recipe uses SFT followed by on-policy distillation to
reduce closed-loop errors. Notably, on-policy distillation increases success
rate significantly compared to SFT, but it also more than doubles the frequency
of looping. We implement an inference-time thinking cap that bounds the cost of
each loop, making the distilled student both more successful and faster per
episode than without it.

Limitations and future work. The thinking cap bounds each loop but does not
stop the student from looping again in the next round, so further improvement
requires preventing looping during training, such as by mixing teacher episodes
into on-policy distillation. Also, we evaluate in simulation only on LIBERO
tasks the teacher and students were trained on. Evaluating on a real robot
would be a natural next step. We also distill a single 9B student and run each
evaluation once, so a smaller 4B student would show how far the speedup
extends.

## AI use statement

We used AI coding assistants for data collection, training, evaluation, and
analysis. We also used AI models to review the literature, make figures, and
edit the text. The authors chose the research direction and experiments,
drafted the text, and take full responsibility for the paper's content.
