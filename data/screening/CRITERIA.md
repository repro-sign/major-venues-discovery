# Screening criteria

A candidate is a paper whose title or abstract matched the deliberately broad search patterns in `discovery/common.py`.
Screening decides whether it is a sign language processing paper. Decisions are in the `*.tsv` files here
(`id`, `title`, `decision`, `reason`); `discovery/merge.py` applies them, later files winning.

Taken without screening:
- every paper in a volume devoted to sign language (`all_volume`: the sign language workshops), and
- every paper whose title names sign language outright (`OBVIOUS` in `discovery/merge.py`).

**Include** when sign language is a primary subject of the paper or a central part of its experiments:
recognition, translation, production, avatars, fingerspelling, sign spotting, segmentation, retrieval, datasets
and corpora, annotation and notation (HamNoSys, SignWriting, glosses of signs), lexicons, linguistics with a
data or computational side, evaluation, and accessibility technology built on sign language.
A general gesture, pose or video paper is included when a sign language dataset or task is one of its main
evaluations, not when sign language is mentioned only in passing.

**Exclude** when "sign" or "gloss" means something else: traffic or road signs, vital signs, the sign of a number
(sign descent, signSGD), signatures, signals, signs of depression or failure, WordNet and dictionary glosses,
interlinear morpheme glosses, LSA (latent semantic analysis), LIS or LSF as other acronyms.
Also exclude deaf or hard-of-hearing topics without sign language (captioning, speech, written-language learning),
lip reading and visemes, co-speech gesture, and Cued Speech, unless sign language is a main part of the work.

Reasons are short and say what the paper is about ("traffic sign detection", "isolated SLR on WLASL").
When only a title is available and it is unclear, the paper's own page was read before deciding.
