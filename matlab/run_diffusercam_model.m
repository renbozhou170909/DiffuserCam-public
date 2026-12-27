function results = run_diffusercam_model(outputDir)
% Model an E test chart and a point source through a DiffuserCam sensor.
    projectDir = fileparts(mfilename('fullpath'));
    if nargin < 1 || isempty(outputDir)
        tag = ['diffusercam_e_model_' datestr(now, 'yyyymmdd_HHMMSSFFF')];
        outputDir = fullfile(projectDir, 'results', tag);
    end
    assert(~exist(outputDir, 'file') && ~exist(outputDir, 'dir'), ...
        'Use a new output directory: %s', outputDir);

    % Use the measured public PSF. Keep its original array coordinate origin.
    assetDir = fullfile(projectDir, 'assets', 'waller_simulation');
    source = jsondecode(fileread(fullfile(assetDir, 'manifest.json')));
    psf = read_gray_block_image(assetDir, source.psf, 12);
    assert(isequal(size(psf), [90 160]) && sum(psf(:)) > 0, 'Unexpected PSF grid or intensity.');
    psf = psf / sum(psf(:));

    truth = read_e_target(assetDir, source.e_target, size(psf));

    % Simulate y = C(h * x) + b + n, using normalized intensity units.
    backgroundLevel = 0.01;
    noiseSigma = 0.001;
    noiseSeed = 42;
    oldRng = rng;
    restoreRng = onCleanup(@() rng(oldRng));
    rng(noiseSeed, 'twister');
    clean = diffusercam_forward(truth, psf);
    noise = noiseSigma * randn(size(truth));
    measurement = clean + backgroundLevel + noise;
    corrected = measurement - backgroundLevel;

    % Fit the background-corrected measurement with the shared FFT solver.
    relativeRidge = 1e-4;
    [fit, checks] = reconstruct_lensless(psf, corrected, relativeRidge, 4000);
    reconstruction = fit.coefficient;
    prediction = diffusercam_forward(reconstruction, psf) + backgroundLevel;
    residual = prediction - measurement;
    signal = prediction - backgroundLevel;
    directError = norm(signal(:) - fit.predictionDN(:)) / norm(signal(:));
    assert(directError < 1e-10, 'FFT and direct forward predictions disagree.');

    truthError = reconstruction - truth;
    mse = mean(truthError(:).^2);
    % Evaluate both images at the same midpoint threshold.
    targetShape = truth >= 0.5;
    estimatedShape = reconstruction >= 0.5;
    overlap = nnz(estimatedShape & targetShape) / nnz(estimatedShape | targetShape);
    metric = struct('reconstructionPSNR', -10 * log10(mse), ...
        'reconstructionRMSE', sqrt(mse), 'shapeIoUAtHalf', overlap, ...
        'measurementRelativeResidual', fit.relativeResidual, ...
        'directPredictionRelativeError', directError, 'converged', fit.converged, ...
        'iterations', fit.iterations, 'relativeGradientMapping', fit.relativeGradientMapping, ...
        'relativePrimalDualGap', fit.relativePrimalDualGap);

    % A centered unit point produces exactly the reference PSF in this model.
    pointSource = zeros(size(psf));
    pointCenter = floor(size(psf) / 2) + 1;
    pointSource(pointCenter(1), pointCenter(2)) = 1;
    pointResponse = diffusercam_forward(pointSource, psf);
    pointResponseError = norm(pointResponse(:) - psf(:)) / norm(psf(:));
    assert(pointResponseError < 1e-12, 'The centered point must reproduce the PSF.');
    % With no simulated noise, use a lighter penalty on the isolated point.
    pointRidge = 1e-8;
    pointFit = reconstruct_lensless(psf, pointResponse, pointRidge, 4000);
    point = struct('truth', pointSource, 'response', pointResponse, ...
        'reconstruction', pointFit.coefficient, 'prediction', pointFit.predictionDN, ...
        'residual', pointFit.residualDN, 'relativeResidual', pointFit.relativeResidual, ...
        'iterations', pointFit.iterations, 'converged', pointFit.converged, ...
        'relativeRidge', pointRidge, 'responseRelativeError', pointResponseError);
    engine = 'MathWorks MATLAB';
    if exist('OCTAVE_VERSION', 'builtin')
        engine = 'GNU Octave';
    end
    results = struct('engine', engine, 'runtime', version, 'psfSource', source.psf, ...
        'targetSource', source.e_target, 'pointTest', point, ...
        'dataset', source.dataset, 'datasetUrl', source.dataset_url, ...
        'truth', truth, 'psf', psf, 'cleanResponse', clean, 'noise', noise, ...
        'measurement', measurement, 'correctedMeasurement', corrected, ...
        'reconstruction', reconstruction, 'prediction', prediction, 'residual', residual, ...
        'backgroundLevel', backgroundLevel, 'noiseSigma', noiseSigma, 'noiseSeed', noiseSeed, ...
        'relativeRidge', relativeRidge, 'metrics', metric, ...
        'operatorChecks', checks, 'solverHistory', fit.history);

    [ok, message] = mkdir(outputDir);
    assert(ok, 'Cannot create output directory: %s', message);
    save(fullfile(outputDir, 'model_results.mat'), 'results', '-v7');
    write_metrics(outputDir, metric);
    write_panels(outputDir, results);
    fprintf('E model | PSNR %.2f dB | IoU %.3f | residual %.3f%% | converged %d\n', ...
        metric.reconstructionPSNR, overlap, 100 * metric.measurementRelativeResidual, metric.converged);
    fprintf('Model results written to %s\n', outputDir);
end

function truth = read_e_target(assetDir, asset, outputSize)
    path = fullfile(assetDir, asset.file);
    read_verified_bytes(path, asset.sha256);
    rgb = imread(path);
    assert((isa(rgb, 'uint8') || islogical(rgb)) && size(rgb, 3) == 3, ...
        'Expected an RGB target stored as 8-bit or bilevel pixels.');
    gray = mean(double(rgb), 3);
    if isa(rgb, 'uint8')
        gray = gray / 255;
    end
    [height, width] = size(gray);
    scale = min(outputSize ./ [height, width]);
    % Pixel-area averaging under a centered uniform scale; the exterior is black.
    rows = coverage_weights(height, outputSize(1), scale);
    cols = coverage_weights(width, outputSize(2), scale);
    truth = min(1, rows * gray * cols.');
end

function weights = coverage_weights(inputLength, outputLength, scale)
    boundaries = inputLength / 2 + ((0:outputLength) - outputLength / 2) / scale;
    left = 0:inputLength-1;
    overlap = min(boundaries(2:end).', left + 1) - max(boundaries(1:end-1).', left);
    weights = scale * max(0, overlap);
end

function write_panels(outputDir, results)
    panelDir = fullfile(outputDir, 'panels');
    [ok, message] = mkdir(panelDir);
    assert(ok, 'Cannot create panel directory: %s', message);
    point = results.pointTest;
    sortedPsf = sort(point.response(:));
    psfDisplayMax = sortedPsf(ceil(0.995 * numel(sortedPsf)));
    write_panel(panelDir, 'sim_point_source.png', point.truth, 1);
    write_panel(panelDir, 'sim_point_psf.png', point.response, psfDisplayMax);
    write_panel(panelDir, 'sim_point_reconstruction.png', point.reconstruction, 1);
    write_panel(panelDir, 'sim_e_target.png', results.truth, 1);
    write_panel(panelDir, 'sim_e_measurement.png', results.measurement, max(results.measurement(:)));
    write_panel(panelDir, 'sim_e_reconstruction.png', results.reconstruction, 1);
end

function write_panel(outputDir, name, values, upper)
    normalized = min(1, max(0, values / upper));
    imwrite(uint8(round(255 * normalized)), fullfile(outputDir, name));
end

function write_metrics(outputDir, metric)
    file = fopen(fullfile(outputDir, 'model_metrics.csv'), 'w');
    assert(file >= 0, 'Cannot write model_metrics.csv.');
    cleanup = onCleanup(@() fclose(file));
    fprintf(file, ['psnr_db,rmse,shape_iou_at_0_5,relative_residual,converged,iterations,' ...
        'relative_gradient_mapping,relative_primal_dual_gap,direct_prediction_relative_error\n']);
    fprintf(file, '%.9g,%.9g,%.9g,%.9g,%d,%d,%.9g,%.9g,%.9g\n', ...
        metric.reconstructionPSNR, metric.reconstructionRMSE, metric.shapeIoUAtHalf, ...
        metric.measurementRelativeResidual, metric.converged, metric.iterations, ...
        metric.relativeGradientMapping, metric.relativePrimalDualGap, ...
        metric.directPredictionRelativeError);
end
