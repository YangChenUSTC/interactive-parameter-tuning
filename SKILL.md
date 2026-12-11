---
name: interactive-parameter-tuning
description: Explore scored parameter sweeps and hyperparameter trials in interactive three-dimensional point clouds or four-parameter slices. Use when the user wants to inspect high- or low-scoring configurations, compare parameter interactions, locate promising regions, or decide which configurations to test next.
---

# Interactive Parameter Tuning

Help the user decide where to test next. The user chooses the objective, review criteria, and experiment batch. Use the viewer to organize existing evidence and compare specific configurations.

1. Identify the parameter columns, numeric metric, and whether higher or lower is better. Confirm consequential ambiguities from the data or the user. Compare rows evaluated under the same protocol, and ask before combining incompatible runs. Preserve parameter values and use a log axis when it reflects how a positive numeric parameter was swept.
2. Build the English viewer with [the input and build reference](references/input-and-build.md). Use the three-parameter point cloud to explore one volume. For four parameters, let the user choose the sliced axis and add, drag, or delete independent slices. With more parameters, first fix the additional parameters to explicit values and report those values. Compare like-for-like subsets if the user requests multiple scenarios.
3. Apply one global ranking filter across all visible slices. Display the selected configuration and its measured metric. Compare the exact same three coordinates across four-parameter slices, including a measured result that falls outside the filter. Treat a missing combination as unmeasured. When there are repeats, label the displayed mean and report how many observations it represents.
4. Use connected-region centers as orientation for ordered grids. A representative is an already measured point nearest its region's center, and its score can differ from the region's best score. Treat results from sparse or uneven sampling as evidence about the sampled configurations. Keep centers from different slices independent unless there is explicit cross-slice tracking.
5. When the user asks for a next batch, propose configurations with a concrete reason such as filling an exact comparison, refining a promising neighborhood, or checking repeatability. The user selects the configurations. Start experiments only when the user requests execution.

With no input data, generate a clearly labeled simulated demo only when the user wants to try the interface. Keep findings from the demo tied to the simulated data.
