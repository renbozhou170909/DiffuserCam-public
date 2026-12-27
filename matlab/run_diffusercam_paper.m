function report = run_diffusercam_paper(paperDir, outputDir, maxSceneIterations, previousMeasuredFile)
% Regenerate all simulation and reconstruction evidence for the LaTeX paper.
% Optionally restart the measured part from a previous measured_results.mat.
    projectDir = fileparts(mfilename('fullpath'));
    if nargin < 1 || isempty(paperDir)
        paperDir = fullfile(projectDir, 'latex_paper');
        if ~isfolder(paperDir)
            paperDir = fullfile(projectDir, '..', 'latex_paper');
        end
    end
    assert(isfile(fullfile(paperDir, 'main.tex')), 'LaTeX main.tex was not found.');
    if nargin < 2 || isempty(outputDir)
        outputDir = fullfile(projectDir, 'results', ...
            ['diffusercam_paper_' datestr(now, 'yyyymmdd_HHMMSSFFF')]);
    end
    if nargin < 3 || isempty(maxSceneIterations)
        maxSceneIterations = 5000;
    end
    if nargin < 4
        previousMeasuredFile = '';
    end
    published = fullfile(paperDir, 'matlab_results');
    assert(~isfile(published) && ~isfolder(published), ...
        'matlab_results already exists. Archive it before publishing another run.');
    assert(~isfile(outputDir) && ~isfolder(outputDir), 'Use a fresh output directory.');
    [ok, message] = mkdir(outputDir);
    assert(ok, 'Cannot create output directory: %s', message);

    simulatedDir = fullfile(outputDir, 'simulation');
    measuredDir = fullfile(outputDir, 'measured');
    simulated = run_diffusercam_model(simulatedDir);
    measured = run_diffusercam_measured(measuredDir, maxSceneIterations, previousMeasuredFile);
    published = publish_diffusercam_results(paperDir, simulatedDir, measuredDir, simulated, measured);
    report = struct('engine', measured.engine, 'engineRelease', measured.release, ...
        'runtime', measured.runtime, 'outputDir', outputDir, ...
        'latexAssets', published, 'simulationMetrics', simulated.metrics, ...
        'measuredResidual', measured.scene.relativeResidual, ...
        'measuredConverged', measured.scene.converged);
    fprintf('Published paper assets produced by %s to %s\n', measured.engine, published);
end
