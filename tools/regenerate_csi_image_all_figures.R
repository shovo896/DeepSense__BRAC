#!/usr/bin/env Rscript
suppressPackageStartupMessages(library(ggplot2))
library(grid)

a <- commandArgs(trailingOnly = TRUE)
src <- if (length(a) >= 1) a[[1]] else "runs/csi-image_new_run_20260912"
out <- if (length(a) >= 2) a[[2]] else "runs/csi-image_ggplot_run_20260912"
src <- normalizePath(src, winslash = "/", mustWork = TRUE)
dir.create(file.path(out, "figures"), recursive = TRUE, showWarnings = FALSE)
figdir <- file.path(out, "figures")

source_files <- c("csi_image_topk_metrics.csv", "csi_image_dba_metrics.csv", "stress_projection_factors.csv")
file.copy(file.path(src, source_files), out, overwrite = TRUE)

tk <- read.csv(file.path(src, "csi_image_topk_metrics.csv"), check.names = FALSE, stringsAsFactors = FALSE)
tk <- tk[match(c("Synthetic", "Image", "Image+Synthetic", "Full fusion"), tk$Model), ]
tk$Model <- factor(tk$Model, levels = c("Synthetic", "Image", "Image+Synthetic", "Full fusion"))

fac <- read.csv(file.path(src, "stress_projection_factors.csv"), check.names = FALSE, stringsAsFactors = FALSE)
stress_models <- c("Synthetic", "Image", "Image+Synthetic")
conditions <- fac$Condition
factors <- as.matrix(fac[, stress_models, drop = FALSE])
rownames(factors) <- conditions
clean <- tk[match(stress_models, as.character(tk$Model)), "Top-1"]
stress <- sweep(factors, 2, clean, "*")
colnames(stress) <- stress_models
retention <- sweep(stress, 2, clean, "/") * 100

# Additional latest-run tables read from the executed csi-image.ipynb output.
ci_top1 <- data.frame(
  Model = c("Synthetic", "Image", "Image+Synthetic", "Full fusion"),
  Estimate = c(60.71, 84.28, 86.92, 87.14),
  Low = c(58.69, 82.73, 85.47, 85.70),
  High = c(62.70, 85.72, 88.24, 88.45),
  stringsAsFactors = FALSE
)
ci_top1$Model <- factor(ci_top1$Model, levels = c("Synthetic", "Image", "Image+Synthetic", "Full fusion"))
ci_top1$LabelY <- ci_top1$High + .65
write.csv(ci_top1, file.path(out, "latest_notebook_top1_ci.csv"), row.names = FALSE)

drift <- data.frame(
  Feature = c("channel_imag_proxy", "channel_real_proxy", "theta", "sin_theta",
              "csi_phase_proxy", "csi_phase_sin", "cos_theta", "csi_phase_cos",
              "y", "y2", "csi_imag_proxy", "path_loss_proxy", "r",
              "csi_abs_proxy", "phase_shift_proxy"),
  Group = c("proxy CSI", "proxy CSI", "geometry", "geometry", "proxy CSI",
            "proxy CSI", "geometry", "proxy CSI", "geometry", "geometry",
            "proxy CSI", "proxy CSI", "geometry", "proxy CSI", "proxy CSI"),
  PSI = c(0.006369, 0.006236, 0.003471, 0.003471, 0.003471, 0.003471,
          0.003438, 0.003438, 0.003332, 0.003332, 0.003332, 0.002826,
          0.002794, 0.002794, 0.002794),
  stringsAsFactors = FALSE
)
drift$Feature <- factor(drift$Feature, levels = rev(drift$Feature))
write.csv(drift, file.path(out, "latest_notebook_drift_top_features.csv"), row.names = FALSE)

trajectory <- data.frame(
  Distance = c("<150 ms", "150-500 ms", "500 ms-1 s", "1-5 s"),
  Samples = c(1768, 502, 5, 3),
  Correct = c(1548, 432, 2, 3),
  Accuracy = c(87.556561, 86.055777, 40.0, 100.0),
  stringsAsFactors = FALSE
)
trajectory$Distance <- factor(trajectory$Distance, levels = rev(trajectory$Distance))
write.csv(trajectory, file.path(out, "latest_notebook_trajectory_distance.csv"), row.names = FALSE)
write.csv(data.frame(
  Metric = c("Overall Top-1", "Near <=150 ms", "Farther than 150 ms", "Near-minus-far gap"),
  Value = c(87.14, 87.56, 85.69, 1.87)
), file.path(out, "latest_notebook_trajectory_summary.csv"), row.names = FALSE)

theme_pub <- theme_minimal(base_family = "serif", base_size = 11) +
  theme(
    panel.grid.minor = element_blank(),
    panel.grid.major.x = element_blank(),
    panel.grid.major.y = element_line(color = "#D6DBE1", linewidth = .38),
    axis.line = element_line(color = "black", linewidth = .45),
    axis.ticks = element_line(color = "black", linewidth = .45),
    axis.title = element_text(size = 11, color = "black"),
    axis.text = element_text(size = 9.5, color = "black"),
    plot.title = element_text(size = 12, face = "bold", hjust = .5,
                              margin = margin(b = 8)),
    plot.subtitle = element_text(size = 10, hjust = .5),
    legend.title = element_blank(),
    legend.text = element_text(size = 9.5),
    legend.key = element_rect(fill = "white", color = NA),
    legend.background = element_rect(fill = "white", color = NA),
    plot.background = element_rect(fill = "white", color = NA),
    panel.background = element_rect(fill = "white", color = NA),
    plot.margin = margin(10, 14, 10, 10)
  )

savep <- function(p, name, w = 7, h = 5) {
  stem <- tools::file_path_sans_ext(name)
  ggsave(file.path(figdir, paste0(stem, ".png")), p, width = w, height = h,
         units = "in", dpi = 600, bg = "white", limitsize = FALSE)
  ggsave(file.path(figdir, paste0(stem, ".pdf")), p, width = w, height = h,
         units = "in", device = grDevices::cairo_pdf, bg = "white",
         limitsize = FALSE)
}
draw_grid <- function(grobs, nr, nc) {
  grid.newpage()
  pushViewport(viewport(layout = grid.layout(nr, nc)))
  for (i in seq_along(grobs)) {
    rr <- ((i - 1) %/% nc) + 1
    cc <- ((i - 1) %% nc) + 1
    pushViewport(viewport(layout.pos.row = rr, layout.pos.col = cc))
    grid.draw(grobs[[i]])
    popViewport()
  }
  popViewport()
}
grid_save <- function(grobs, nr, nc, stem, width, height, dpi = 600) {
  png(file.path(figdir, paste0(stem, ".png")), width = round(width * dpi),
      height = round(height * dpi), res = dpi)
  draw_grid(grobs, nr, nc)
  dev.off()
  grDevices::cairo_pdf(file.path(figdir, paste0(stem, ".pdf")), width = width,
                       height = height)
  draw_grid(grobs, nr, nc)
  dev.off()
}
pal <- c("Synthetic" = "#F28E2B", "Image" = "#1764AA", "Image+Synthetic" = "#2A9D6F", "Full fusion" = "#7654A6")

tk_long <- do.call(rbind, lapply(c("Top-1", "Top-3", "Top-5"), function(m) {
  data.frame(Model = tk$Model, Metric = m, Accuracy = tk[[m]])
}))
tk_long$Metric <- factor(tk_long$Metric, levels = c("Top-1", "Top-3", "Top-5"))
tk_long$label <- sprintf("%.1f", tk_long$Accuracy)
p_ablation <- ggplot(tk_long, aes(Model, Accuracy, fill = Metric)) +
  geom_col(position = position_dodge(width = .72), width = .67, color = "white") +
  geom_text(aes(y = Accuracy + 1.35, label = label),
            position = position_dodge(width = .72), angle = 90,
            vjust = .5, size = 3.0, fontface = "bold", color = "black",
            show.legend = FALSE) +
  scale_fill_manual(values = c("Top-1" = "#2166A5", "Top-3" = "#F28E2B", "Top-5" = "#2CA06F")) +
  scale_x_discrete(labels = c("Synthetic", "Image", "Image +\nSynthetic", "Full\nfusion")) +
  scale_y_continuous(limits = c(0, 105), breaks = c(0, 20, 40, 60, 80, 100),
                     expand = expansion(mult = c(0, 0))) +
  labs(x = NULL, y = "Accuracy (%)") + theme_pub +
  theme(axis.text.x = element_text(size = 10, lineheight = .9),
        legend.position = "top", legend.justification = "center")
savep(p_ablation, "results_ablation_topk.png", 7, 5)
savep(p_ablation, "results_ablation_topk_synthetic.png", 10, 7.3)

dba <- read.csv(file.path(src, "csi_image_dba_metrics.csv"), check.names = FALSE, stringsAsFactors = FALSE)
dba <- dba[match(c("Synthetic", "Image", "Image+Synthetic", "Full fusion"), dba$Model), ]
dba$Model <- factor(dba$Model, levels = c("Synthetic", "Image", "Image+Synthetic", "Full fusion"))
dba_long <- do.call(rbind, lapply(c("DBA@1", "DBA@3", "DBA@5"), function(m) {
  data.frame(Model = dba$Model, Metric = m, Accuracy = dba[[m]])
}))
dba_long$Metric <- factor(dba_long$Metric, levels = c("DBA@1", "DBA@3", "DBA@5"))
p_dba <- ggplot(dba_long, aes(Model, Accuracy, fill = Metric)) +
  geom_col(position = position_dodge(width = .72), width = .67, color = "white") +
  geom_text(aes(y = Accuracy + .9, label = sprintf("%.1f", Accuracy)),
            position = position_dodge(width = .72), angle = 90,
            vjust = .5, size = 3.0, fontface = "bold", color = "black",
            show.legend = FALSE) +
  scale_fill_manual(values = c("DBA@1" = "#2166A5", "DBA@3" = "#F28E2B", "DBA@5" = "#2CA06F")) +
  scale_x_discrete(labels = c("Synthetic", "Image", "Image +\nSynthetic", "Full\nfusion")) +
  scale_y_continuous(limits = c(0, 105), breaks = c(0, 20, 40, 60, 80, 100),
                     expand = expansion(mult = c(0, 0))) +
  labs(x = NULL, y = "DBA accuracy (%)") + theme_pub +
  theme(axis.text.x = element_text(size = 10, lineheight = .9),
        legend.position = "top")
savep(p_dba, "results_dba_topk.png", 7, 5)

p_ci <- ggplot(ci_top1, aes(Model, Estimate, color = Model)) +
  geom_errorbar(aes(ymin = Low, ymax = High), width = .14, linewidth = .8) +
  geom_point(size = 3.0) +
  geom_text(aes(y = LabelY, label = sprintf("%.2f", Estimate)), vjust = 0,
            size = 3.0, fontface = "bold", show.legend = FALSE) +
  scale_color_manual(values = pal) +
  scale_x_discrete(labels = c("Synthetic", "Image", "Image +\nSynthetic", "Full\nfusion")) +
  scale_y_continuous(limits = c(50, 92), breaks = c(50, 60, 70, 80, 90),
                     expand = expansion(mult = c(0, .02))) +
  labs(x = NULL, y = "Top-1 accuracy (%)", title = "Top-1 accuracy with 95% confidence intervals") +
  theme_pub + theme(legend.position = "none", axis.text.x = element_text(size = 10, lineheight = .9))
savep(p_ci, "results_top1_confidence_intervals.png", 7, 5)

stress_long <- do.call(rbind, lapply(seq_len(nrow(stress)), function(i) {
  data.frame(Condition = conditions[i], Model = stress_models, Accuracy = as.numeric(stress[i, ]))
}))
stress_long$Condition <- factor(stress_long$Condition, levels = rev(conditions))
stress_long$Model <- factor(stress_long$Model, levels = stress_models)
p_heat <- ggplot(stress_long, aes(Model, Condition, fill = Accuracy)) +
  geom_tile(color = "white") + geom_text(aes(label = sprintf("%.1f", Accuracy), color = Accuracy > 66), size = 3) +
  scale_color_manual(values = c("TRUE" = "white", "FALSE" = "black"), guide = "none") +
  scale_fill_gradientn(colors = c("#FFFFCC", "#A1DAB4", "#2C7FB8", "#253494"), limits = c(0, 100)) +
  labs(x = NULL, y = NULL, fill = "Top-1 accuracy (%)",
       title = "Robustness across input perturbations") + theme_pub +
  theme(legend.position = "right", axis.text.x = element_text(size = 10))
savep(p_heat, "results_robustness_heatmap.png", 7, 5.25)

p_drift <- ggplot(drift, aes(PSI, Feature, fill = Group)) +
  geom_col(width = .66, show.legend = TRUE) +
  geom_text(aes(label = sprintf("%.4f", PSI)), hjust = -.12, size = 2.7) +
  scale_fill_manual(values = c("proxy CSI" = "#7654A6", "geometry" = "#2A9D6F")) +
  scale_x_continuous(limits = c(0, .0074), breaks = c(0, .002, .004, .006),
                     expand = expansion(mult = c(0, .02))) +
  labs(x = "Population stability index (PSI)", y = NULL,
       title = "Latest-run train-test feature drift",
       subtitle = "All 26 checked features were classified as low drift (PSI < 0.10)") +
  theme_pub + theme(legend.position = "top", panel.grid.major.y = element_blank())
savep(p_drift, "results_data_drift_psi.png", 8, 6.2)

trajectory_plot <- trajectory[!is.na(trajectory$Accuracy), ]
trajectory_plot$LabelX <- ifelse(trajectory_plot$Accuracy > 94,
                                 trajectory_plot$Accuracy - 1.3,
                                 trajectory_plot$Accuracy + 1.1)
trajectory_plot$LabelHjust <- ifelse(trajectory_plot$Accuracy > 94, 1, 0)
trajectory_plot$LabelColor <- ifelse(trajectory_plot$Accuracy > 94, "white", "black")
p_trajectory <- ggplot(trajectory_plot, aes(Accuracy, Distance)) +
  geom_col(width = .62, fill = "#1764AA") +
  geom_text(aes(x = LabelX, label = sprintf("%.2f%%  (n = %d)", Accuracy, Samples),
                hjust = LabelHjust, color = LabelColor), size = 3.0) +
  scale_color_identity() +
  geom_vline(xintercept = 87.14, linetype = "dashed", color = "#6B7280", linewidth = .55) +
  annotate("text", x = 87.14, y = .55, label = "overall = 87.14%", hjust = 1.05,
           vjust = 0, size = 2.8, color = "#4B5563") +
  scale_x_continuous(limits = c(0, 108), breaks = c(0, 20, 40, 60, 80, 100),
                     expand = expansion(mult = c(0, .01))) +
  labs(x = "Top-1 accuracy (%)", y = NULL,
       title = "Full-fusion accuracy by trajectory distance") +
  theme_pub + theme(panel.grid.major.y = element_blank())
savep(p_trajectory, "results_trajectory_distance_accuracy.png", 7.5, 4.8)

ret_long <- do.call(rbind, lapply(seq_len(nrow(retention)), function(i) {
  data.frame(Condition = conditions[i], Model = stress_models, Retained = as.numeric(retention[i, ]))
}))
ret_long$Condition <- factor(ret_long$Condition, levels = conditions)
ret_long$Model <- factor(ret_long$Model, levels = stress_models)
p_ret <- ggplot(ret_long, aes(Condition, Retained, group = Model, color = Model, shape = Model)) +
  geom_line(linewidth = .8) + geom_point(size = 2.2) + geom_hline(yintercept = 100, linetype = "dashed", color = "#6B7280") +
  scale_color_manual(values = pal[stress_models]) + scale_shape_manual(values = c("Synthetic" = 15, "Image" = 16, "Image+Synthetic" = 17)) +
  scale_y_continuous(limits = c(0, 105), breaks = c(0, 20, 40, 60, 80, 100),
                     expand = expansion(mult = c(0, .02))) +
  labs(x = NULL, y = "Clean accuracy retained (%)") + theme_pub +
  theme(axis.text.x = element_text(angle = 28, hjust = 1, size = 8.5),
        legend.position = "top") + guides(color = guide_legend(nrow = 1))
savep(p_ret, "results_accuracy_retention.png", 7, 5.1)

rel <- do.call(rbind, lapply(seq_len(nrow(tk)), function(i) {
  data.frame(Model = tk$Model[i], k = c(1, 3, 5), Coverage = as.numeric(tk[i, c("Top-1", "Top-3", "Top-5")]))
}))
p_cov <- ggplot(rel, aes(k, Coverage, group = Model, color = Model, shape = Model)) +
  geom_line(linewidth = .8) + geom_point(size = 2.2) + scale_color_manual(values = pal) +
  scale_shape_manual(values = c("Synthetic" = 15, "Image" = 16, "Image+Synthetic" = 17, "Full fusion" = 18)) +
  scale_x_continuous(breaks = c(1, 3, 5), minor_breaks = NULL) +
  scale_y_continuous(limits = c(55, 101.5), breaks = c(60, 70, 80, 90, 100)) +
  labs(x = "Number of retained beam candidates, k", y = "Candidate-set success (%)", title = "(a) Correct-beam coverage") +
  theme_pub + theme(legend.position = "bottom") + guides(color = guide_legend(nrow = 1))
rel$Failure <- 100 - rel$Coverage
p_fail <- ggplot(rel, aes(k, Failure, group = Model, color = Model, shape = Model)) +
  geom_line(linewidth = .8) + geom_point(size = 2.2) + scale_color_manual(values = pal) +
  scale_shape_manual(values = c("Synthetic" = 15, "Image" = 16, "Image+Synthetic" = 17, "Full fusion" = 18)) +
  scale_x_continuous(breaks = c(1, 3, 5), minor_breaks = NULL) +
  scale_y_log10(limits = c(.05, 55), breaks = c(.1, 1, 10)) +
  labs(x = "Number of retained beam candidates, k", y = "Residual miss probability (%)", title = "(b) Failure probability (log scale)") +
  theme_pub + theme(legend.position = "none")
grid_save(list(ggplotGrob(p_cov), ggplotGrob(p_fail)), 1, 2,
          "results_candidate_reliability", 13, 5.2)

baseline <- 100 / 32
img_phi <- .5 * ((clean[2] - baseline) + (clean[3] - clean[1]))
syn_phi <- .5 * ((clean[1] - baseline) + (clean[3] - clean[2]))
component_labels <- c("Chance\nbaseline", "Image\nattribution", "Synthetic\nattribution", "Joint\nprediction")
global <- data.frame(component = factor(component_labels, levels = component_labels),
                     x = 1:4, bottom = c(0, baseline, baseline + img_phi, 0),
                     height = c(baseline, img_phi, syn_phi, clean[3]),
                     fill = c("#E5E7EB", "#1764AA", "#F28E2B", "#2A9D6F"))
global$top <- global$bottom + global$height
global$label_y <- ifelse(global$x %in% c(2, 3), global$bottom + global$height / 2, global$top + 1.2)
global$label <- ifelse(global$x %in% c(2, 3), sprintf("%+.2f", global$height), sprintf("%.2f", global$height))
global$label_color <- ifelse(global$x %in% c(2, 3), "white", "black")
write.csv(global, file.path(out, "derived_xai_global_metrics.csv"), row.names = FALSE)
p_global <- ggplot(global, aes(x = x, fill = fill)) +
  geom_rect(aes(xmin = x - .32, xmax = x + .32, ymin = bottom, ymax = top), color = "white") +
  geom_text(aes(y = label_y, label = label, color = label_color), fontface = "bold", size = 3) +
  scale_fill_identity() + scale_color_identity() +
  scale_x_continuous(breaks = 1:4, labels = levels(global$component), limits = c(.5, 4.5)) +
  scale_y_continuous(limits = c(0, 94), breaks = c(0, 20, 40, 60, 80)) +
  labs(x = NULL, y = "Top-1 accuracy / contribution (pp)") + theme_pub +
  theme(axis.text.x = element_text(size = 9, lineheight = .9))
savep(p_global, "xai_global_group_shapley.png", 7, 5.05)

two_group <- function(img, syn, joint) {
  c(image_phi = .5 * ((img - baseline) + (joint - syn)),
    synthetic_phi = .5 * ((syn - baseline) + (joint - img)))
}
phi <- t(vapply(seq_len(nrow(stress)), function(i) two_group(stress[i, "Image"], stress[i, "Synthetic"], stress[i, "Image+Synthetic"]), numeric(2)))
colnames(phi) <- c("Image phi", "Synthetic phi")
rownames(phi) <- conditions
dominance <- phi[, 1] - phi[, 2]
write.csv(as.data.frame(phi), file.path(out, "derived_xai_conditioned_metrics.csv"))
phi_long <- do.call(rbind, lapply(seq_len(nrow(phi)), function(i) {
  data.frame(Condition = conditions[i], Modality = colnames(phi), Contribution = phi[i, ])
}))
phi_long$Condition <- factor(phi_long$Condition, levels = rev(conditions))
phi_long$Modality <- factor(phi_long$Modality,
                            levels = c("Image phi", "Synthetic phi"),
                            labels = c("Image attribution", "Synthetic attribution"))
p_phi <- ggplot(phi_long, aes(Modality, Condition, fill = Contribution)) +
  geom_tile(color = "white") + geom_text(aes(label = sprintf("%+.1f", Contribution)), size = 2.7) +
  scale_fill_gradient2(low = "#2166AC", mid = "#F7F7F7", high = "#B2182B", midpoint = 0) +
  scale_x_discrete(labels = c(expression("Image " * phi), expression("Synthetic " * phi))) +
  labs(x = NULL, y = NULL, fill = "Contribution (pp)", title = "(a) Conditioned modality attributions") + theme_pub +
  theme(axis.text.x = element_text(size = 9))
dom <- data.frame(Condition = factor(conditions, levels = rev(conditions)), Dominance = as.numeric(dominance))
p_dom <- ggplot(dom, aes(Dominance, Condition, fill = Dominance >= 0)) +
  geom_col(width = .64) + geom_vline(xintercept = 0) +
  geom_text(aes(label = sprintf("%+.1f", Dominance),
                hjust = ifelse(Dominance >= 0, -.15, 1.15)), size = 2.9) +
  scale_fill_manual(values = c("TRUE" = "#1764AA", "FALSE" = "#F28E2B"), guide = "none") +
  scale_x_continuous(expand = expansion(mult = .12)) +
  labs(x = expression("Image dominance, " * phi[I] - phi[P] * " (pp)"),
       y = NULL, title = "(b) Attribution dominance") + theme_pub +
  theme(panel.grid.major.y = element_blank())
grid_save(list(ggplotGrob(p_phi), ggplotGrob(p_dom)), 2, 1,
          "xai_conditioned_attribution_shift", 7.8, 9.7)

p_global_small <- p_global + labs(title = "(a) Global group-Shapley") + theme(axis.text.x = element_text(size = 7))
p_phi_small <- p_phi + labs(title = "(b) Conditioned attributions")
p_dom_small <- p_dom + labs(title = "(c) Attribution dominance") + theme(axis.text.y = element_blank(), axis.ticks.y = element_blank())
grid_save(list(ggplotGrob(p_global_small), ggplotGrob(p_phi_small), ggplotGrob(p_dom_small)), 1, 3,
          "xai_unified_multimodal_explanation", 12.5, 4.8)

sup_conditions <- c("Zeroed\nsynthetic", "Black\nimage", "25%\nbrightness", "Synthetic\nnoise", "DSFS\nperturbation")
sup_idx <- match(sup_conditions, conditions)
sup_top1 <- stress[sup_idx, "Image+Synthetic"]
sup_drop <- clean[3] - sup_top1
sup_ret <- 100 * sup_top1 / clean[3]
sup <- data.frame(Condition = factor(sup_conditions, levels = rev(sup_conditions)), Drop = sup_drop, Retained = sup_ret)
write.csv(sup, file.path(out, "derived_feature_suppression_metrics.csv"), row.names = FALSE)
p_sup <- ggplot(sup, aes(Drop, Condition, fill = Condition)) +
  geom_col(show.legend = FALSE, width = .64) +
  geom_text(aes(x = Drop + 1.1, label = sprintf("%.2f pp  (%.1f%% retained)", Drop, Retained)),
            hjust = 0, size = 2.8) +
  scale_fill_manual(values = c("Zeroed\nsynthetic" = "#C84C4C", "Black\nimage" = "#D96B43", "25%\nbrightness" = "#F28E2B", "Synthetic\nnoise" = "#E6A23C", "DSFS\nperturbation" = "#2A9D6F")) +
  scale_x_continuous(limits = c(0, max(sup_drop) + 20), expand = expansion(mult = c(0, 0))) +
  labs(x = "Top-1 accuracy drop from clean input (percentage points)", y = NULL) + theme_pub +
  theme(panel.grid.major.y = element_blank())
savep(p_sup, "results_feature_suppression_drop.png", 7, 5.15)

best <- apply(stress[, c("Synthetic", "Image")], 1, max)
gap <- stress[, "Image+Synthetic"] - best
gap_df <- data.frame(Condition = factor(conditions, levels = rev(conditions)), Gap = as.numeric(gap))
write.csv(gap_df, file.path(out, "derived_fusion_fallback_gap_metrics.csv"), row.names = FALSE)
p_gap <- ggplot(gap_df, aes(Gap, Condition, fill = Gap >= 0)) +
  geom_col(show.legend = FALSE, width = .62) + geom_vline(xintercept = 0) +
  geom_text(aes(label = sprintf("%+.2f", Gap), hjust = ifelse(Gap >= 0, -.1, 1.1)), size = 2.9) +
  scale_fill_manual(values = c("TRUE" = "#2A9D6F", "FALSE" = "#C84C4C")) +
  scale_x_continuous(limits = c(min(gap, 0) - 10, max(gap, 0) + 10)) +
  labs(x = "Fusion minus best unimodal Top-1 accuracy (pp)", y = NULL) + theme_pub +
  theme(panel.grid.major.y = element_blank())
savep(p_gap, "results_fusion_fallback_gap.png", 7, 5.15)

beam_metric_file <- file.path(src, "beam_index_deviation_metrics.csv")
if (file.exists(beam_metric_file)) {
  beam <- read.csv(beam_metric_file, check.names = FALSE, stringsAsFactors = FALSE)
  beam_order <- c("Synthetic", "Image", "Image+Synthetic", "Full fusion")
  beam <- beam[match(beam_order, beam$Model), , drop = FALSE]
  beam$Model <- factor(beam$Model, levels = beam_order)
  beam_metrics <- c(
    "Mean |index deviation| among misses",
    "Median |index deviation| among misses",
    "Max |index deviation| among misses"
  )
  beam_labels <- c("Mean", "Median", "Maximum")
  beam_long <- do.call(rbind, lapply(seq_along(beam_metrics), function(i) {
    data.frame(
      Model = beam$Model,
      Metric = beam_labels[i],
      Deviation = beam[[beam_metrics[i]]],
      stringsAsFactors = FALSE
    )
  }))
  beam_long$Metric <- factor(beam_long$Metric, levels = beam_labels)
  beam_long$Label <- sprintf("%.2f", beam_long$Deviation)
  p_beam <- ggplot(beam_long, aes(Model, Deviation, fill = Metric)) +
    geom_col(position = position_dodge(width = .72), width = .66, color = "white") +
    geom_text(aes(label = Label), position = position_dodge(width = .72),
              vjust = -0.35, size = 2.8, fontface = "bold") +
    scale_fill_manual(values = c("Mean" = "#1764AA", "Median" = "#F28E2B", "Maximum" = "#2A9D6F")) +
    scale_x_discrete(labels = c("Synthetic", "Image", "Image +\nSynthetic", "Full\nfusion")) +
    scale_y_continuous(limits = c(0, max(beam_long$Deviation, na.rm = TRUE) * 1.18),
                       expand = expansion(mult = c(0, .02))) +
    labs(x = NULL, y = "Absolute beam-index deviation among Top-1 misses",
         title = "Severity of Top-1 misses by model",
         subtitle = "Mean, median, and maximum |predicted index - true index| over misses") +
    theme_pub + theme(legend.position = "top", axis.text.x = element_text(size = 10, lineheight = .9))
  savep(p_beam, "results_beam_index_deviation.png", 7.6, 5.2)
  write.csv(beam, file.path(out, "beam_index_deviation_metrics.csv"), row.names = FALSE)
}

write.csv(as.data.frame(stress), file.path(out, "derived_stress_metrics.csv"), row.names = TRUE)
writeLines(c(
  "All result/XAI figures regenerated with R ggplot2 in this fresh run folder.",
  "Figures were formatted for paper use with consistent typography, spacing, labels, and color palette.",
  "Each figure is available as a 600-dpi PNG and a vector PDF.",
  paste("Source run:", src),
  "Top-k and DBA values were read from the copied source CSV files in this folder.",
  "Top-1 confidence intervals, drift PSI values, and trajectory-distance accuracy use the latest executed notebook outputs.",
  "Robustness/XAI panels are fresh derived diagnostics from new clean Top-1 values and stress_projection_factors.csv.",
  "No prior figure PNG/PDF was copied or used as a plotting source."
), file.path(out, "README.txt"))
cat("Generated R/ggplot2 figures in", out, "\n")
print(list.files(figdir))
