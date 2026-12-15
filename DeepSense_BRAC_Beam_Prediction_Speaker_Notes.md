# DeepSense BRAC — Presentation Speaker Notes

**Deck:** `DeepSense_BRAC_Beam_Prediction_2026-11-24.pptx`  
**Date:** 24 November 2026  
**Official results:** fixed Scenario 23 split, 1,139 test samples.

## Suggested timing

- 15-minute path: slides 1–15 at ~45–60 s each; skip slide 16 (backup).
- 10-minute path: 1, 2, 4, 6, 7, 10, 11, 12, 14, 15; keep 16 for Q&A.
- The 15-minute path leaves ~30 s for transitions; the results and robustness slides are the core.

## Slide 01

Welcome. In the next 15 minutes I will show how we predict the serving mmWave beam for a real UAV link using only an RGB camera and the GPS position the drone already carries. The headline is 86.57% Top-1 and 99.91% Top-5 on the fixed DeepSense Scenario 23 test partition. I will also be explicit about what the evidence does not prove.

## Slide 02

Start with the cost. A 32-beam codebook gives the link gain it needs, but every candidate beam must be measured. That sweep costs latency, airtime and energy. The camera and GPS are already on the platform, so the question is whether they can replace most of the sweep. The photo shows the difficulty: the drone is a tiny object against the sky.

## Slide 03

Prior work gives us three reference points. Position-only is cheap but coarse; vision-only is rich but brittle; LiDAR, radar and measured CSI are powerful but add hardware, calibration and power. Our bet is the lightest useful combination: RGB plus existing GPS, with a deterministic position lifting we call proxy CSI. It is not measured CSI.

## Slide 04

Scenario 23 is a real 60 GHz UAV link. A stationary unit has a camera and a 16-element phased array; the drone carries a quasi-omni transmitter, GPS and inertial sensors. We retain every alternate entry of the 64-beam power sweep to get 32 candidates, then label each sample by the measured-power argmax. The fixed partitions are 6,832 train, 3,416 validation and 1,139 test; 29 of the 32 beams appear. The position map shows why position helps but is not a deterministic label.

## Slide 05

Four contributions. One, an aligned image-position pipeline with leak-free normalization. Two, a staged EfficientNet-B3 fusion network. Three, an explicitly defined proxy-channel lifting. Four, an evidence audit: Top-k ablation, PSI/KS drift, six stress conditions and group Shapley. The last one matters as much as the accuracy.

## Slide 06

Here is the architecture. Three branches: EfficientNet-B3 gives a 1,536-dimensional image feature; the 11-dimensional proxy goes through a 256-unit MLP; the 15-dimensional geometry goes through a 96-unit MLP. Fusion happens in two stages. First image plus proxy, producing a 256-dimensional joint feature. Then geometry is added through a final 352-to-768-to-384-to-32 classifier. The image and proxy encoders are frozen before the geometry stage, so the small branch cannot destabilize what already works.

## Slide 07

The proxy is the conceptual contribution. From x and y we build range, angle, sine and cosine, a phase-like term, an attenuation-like term, log distance, and in-phase/quadrature components. This gives a shallow MLP a coordinate system in which distance and direction are explicit. The warning is important: this is a deterministic feature lifting, not a channel estimate. There is no CSI measurement and no extra sensor at inference.

## Slide 08

The geometry branch adds motion: deltas, speed, heading and nonlinear terms. But motion is exactly where the fixed split shifts. Speed has PSI 0.473, delta-x 0.308, delta-y 0.249; heading and position interactions are low. The beam-label marginal is stable, with JS divergence 0.0081. So the shift is in motion, not in which beams appear. That is the first hint that extra geometry may not help.

## Slide 09

Training is deliberately staged. Image-only for 20 epochs, proxy-only for 100, image-plus-proxy fusion for 20, then geometry and the final head for 32. Each stage freezes what it should not disturb. Batch size is 16, seed is 42, normalization is fitted on the fitting partition only. The controller and early stopping see validation; the reported numbers are best-observed on the fixed test partition, which I will flag as a limitation.

## Slide 10

This is the main result. Proxy alone reaches 60.32% Top-1, so position is genuinely informative. Image alone reaches 85.43%, so vision is the dominant modality. Adding the proxy gives 86.57% Top-1, 99.65% Top-3 and 99.91% Top-5. That is +1.14 points at Top-1. Adding the explicit geometry branch gives 86.39%, 0.18 points lower, so it does not help on this split. The Top-3 and Top-5 numbers are the operationally important ones: the correct beam is missing from a three-candidate shortlist only four times in 1,139 samples, and from a five-candidate shortlist once.

## Slide 11

This slide turns accuracy into system cost. With image plus proxy, a three-beam refinement sweep contains the true beam 99.65% of the time; a five-beam sweep 99.91%. That is roughly a ten-fold reduction in measurements relative to sweeping all 32 beams, with a bounded residual risk. The grid is illustrative; the actual shortlist changes per sample.

## Slide 12

Stress tests show the two modalities fail differently. If the camera goes black, image-only falls to 23.18%, but fusion retains 44.60%; the proxy is a useful fallback. If the proxy is zeroed, fusion collapses to 8.52% even though image-only is still 85.43%. That is co-adaptation: the fusion head learned to rely on the proxy geometry. A synthetic NLOS-like perturbation costs only 2.46 points because the image still carries the decision. The fix is modality dropout, presence indicators and reliability-aware gating, not more capacity.

## Slide 13

Group Shapley confirms both modalities contribute: image +54.28 points, proxy +29.17, joint 86.57. But the conditioned attributions expose the same co-adaptation. Under a black image, proxy attribution rises to +39.3 points. Under a zeroed proxy, image attribution rises to +43.0 points, yet the joint model still collapses. The model does not have a learned fallback policy; it has a brittle joint interface.

## Slide 14

Four boundaries. First, one scenario, one fixed split, one seed; we have not measured cross-site, cross-weather or repeated-seed generalization. Second, checkpoints were retained while monitoring the official test partition, so the numbers are best-observed and may be optimistic; a definitive study needs validation-only selection. Third, the stress conditions are synthetic diagnostics, not measured failures. Fourth, no edge latency, memory or energy numbers. The claim is a strong fixed-split result and an honest reliability audit, not deployment readiness.

## Slide 15

To conclude: camera plus proxy CSI reaches 86.57% Top-1 and 99.91% Top-5 on the fixed split. The proxy adds 1.14 points over image-only; extra geometry does not help here. The main risks are motion drift and missing-modality brittleness. The next steps are validation-only selection, multi-seed and cross-scenario tests, modality dropout with uncertainty-aware gating, temporal tracking, and edge measurements. Thank you; I am happy to take questions.

## Slide 16

Backup slide, not part of the main talk. It contains the full official result table, the later stratified re-run with its split caveat, protocol notes and the key references. Use it for questions about exact numbers or comparability.

