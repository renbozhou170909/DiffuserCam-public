function results = run_diffusercam_measured(outputDir, maxSceneIterations, previousMeasuredFile, maxSceneSeconds)
% Reconstruct the T0045 scene and its calibration point from their RAW frames.
% Run from the source root, with the supplied assets/measured_t0045 folder.
% With previousMeasuredFile, restart momentum from a compatible saved scene.
    engine = 'MathWorks MATLAB';
    release = '';
    if exist('OCTAVE_VERSION', 'builtin')
        engine = 'GNU Octave';
    else
        release = version('-release');
    end
    root = fileparts(mfilename('fullpath'));
    if nargin < 1 || isempty(outputDir)
        stamp = datestr(now, 'yyyymmdd_HHMMSSFFF');
        outputDir = fullfile(root, 'results', ['diffusercam_measured_' stamp]);
    end
    if nargin < 2 || isempty(maxSceneIterations)
        maxSceneIterations = 5000;
    end
    if nargin < 3
        previousMeasuredFile = '';
    end
    if nargin < 4
        maxSceneSeconds = Inf;
    end
    validateattributes(maxSceneSeconds, {'numeric'}, {'scalar','real','positive'});
    validateattributes(maxSceneIterations, {'numeric'}, {'scalar','real','finite','integer','positive'});
    assert(~exist(outputDir, 'dir') && ~exist(outputDir, 'file'), ...
        'Use a new output directory: %s', outputDir);

    inputDir = fullfile(root, 'assets', 'measured_t0045');
    source = jsondecode(fileread(fullfile(inputDir, 'manifest.json')));
    sceneDN = read_raw8_g1(fullfile(inputDir, source.scene.file), source.geometry, source.scene.sha256);
    pointDN = read_raw8_g1(fullfile(inputDir, source.point.file), source.geometry, source.point.sha256);
    assert(isequal(size(sceneDN), [320 400]) && isequal(size(pointDN), size(sceneDN)), ...
        'The measured protocol expects two 320-by-400 G1 arrays.');
    assert(sum(pointDN(:)) > 0, 'The calibration point frame is empty.');
    psf = pointDN / sum(pointDN(:));

    % Use the same finite linear-convolution crop as the original run.
    geometry = struct('objectSize', [640 800], 'fftSize', [960 1200], 'cropStart', [321 401]);
    ridge = 1e-8;
    startingIterations = 0;
    initialCoefficient = [];
    if ~isempty(previousMeasuredFile)
        checkpoint = load(previousMeasuredFile, 'results');
        previous = checkpoint.results;
        assert(strcmp(previous.engine, engine) && strcmp(previous.runtime, version), ...
            'The checkpoint was generated with a different MATLAB runtime.');
        assert(isequal(previous.sceneGeometry, geometry) && ...
            previous.scene.relativeRidge == ridge && ...
            isequal(previous.scene.measurementDN, sceneDN) && ...
            isequal(previous.scene.psfSum1, psf) && ...
            isequal(previous.source, source), ...
            'The checkpoint does not match the measured inputs and model.');
        startingIterations = previous.scene.iterations;
        initialCoefficient = previous.scene.coefficient;
        fprintf('Restarting acceleration from the saved %d-iteration solution.\n', startingIterations);
    end
    fprintf('%s %s | T0045 expanded scene\n', engine, version);
    [scene, sceneChecks] = reconstruct_lensless( ...
        psf, sceneDN, ridge, maxSceneIterations, geometry, initialCoefficient, maxSceneSeconds);
    scene.startingIterations = startingIterations;
    scene.additionalIterations = scene.iterations;
    if startingIterations > 0
        scene.iterations = scene.iterations + startingIterations;
        scene.history(:, 1) = scene.history(:, 1) + startingIterations;
        scene.history = [previous.scene.history; scene.history(2:end, :)];
        scene.elapsedSeconds = scene.elapsedSeconds + previous.scene.elapsedSeconds;
    end
    scene.measurementDN = sceneDN;
    scene.psfSum1 = psf;
    centerStart = floor(geometry.objectSize / 2) - floor(size(sceneDN) / 2) + 1;
    rows = centerStart(1) + (0:size(sceneDN, 1)-1);
    cols = centerStart(2) + (0:size(sceneDN, 2)-1);
    scene.centerCoefficient = scene.coefficient(rows, cols);
    scene.checks = sceneChecks;
    scene.checks.reconstructedPredictionDirectSampleError = check_prediction( ...
        scene.coefficient, psf, scene.predictionDN, geometry.cropStart);

    % Closed-loop point check: the same downsampled exposure defines both
    % the normalized kernel and the target measurement in sensor DN.
    blockSize = 4;
    pointSize = size(pointDN) / blockSize;
    blocks = reshape(pointDN, blockSize, pointSize(1), blockSize, pointSize(2));
    pointSmallDN = reshape(mean(mean(blocks, 1), 3), pointSize);
    pointPsf = pointSmallDN / sum(pointSmallDN(:));
    [point, pointChecks] = reconstruct_lensless(pointPsf, pointSmallDN, 1e-7, 4000);
    point.measurementDN = pointSmallDN;
    point.psfSum1 = pointPsf;
    point.center = floor(pointSize / 2) + 1;
    point.truth = zeros(pointSize);
    point.truth(point.center(1), point.center(2)) = 1;
    [point.peakCoefficient, peakIndex] = max(point.coefficient(:));
    [peakRow, peakCol] = ind2sub(pointSize, peakIndex);
    point.peakLocation = [peakRow, peakCol];
    point.peakMatchesCenter = isequal(point.peakLocation, point.center);
    point.checks = pointChecks;
    point.checks.reconstructedPredictionDirectSampleError = check_prediction( ...
        point.coefficient, pointPsf, point.predictionDN, point.center);

    results = struct('engine', engine, 'release', release, ...
        'runtime', version, 'source', source, 'sceneGeometry', geometry, ...
        'scene', scene, 'point', point, 'sceneIterationLimit', startingIterations + maxSceneIterations, ...
        'pointBlockSize', blockSize, 'pointUsesCalibrationFrameAsMeasurement', true, ...
        'sceneHasRegisteredTruth', false);
    [ok, message] = mkdir(outputDir);
    assert(ok, 'Cannot create output directory: %s', message);
    save(fullfile(outputDir, 'measured_results.mat'), 'results', '-v7');
    metrics = [metrics_row('scene', scene), metrics_row('point', point)];
    write_metrics(outputDir, metrics);
    write_panels(root, outputDir, scene, point);
    fprintf('Scene | %d iterations | converged %d | relative residual %.6f%% | RMS %.6f DN\n', ...
        scene.iterations, scene.converged, 100 * scene.relativeResidual, scene.residualRmsDN);
    fprintf('Point | %d iterations | converged %d | peak row %d, col %d | centered %d\n', ...
        point.iterations, point.converged, peakRow, peakCol, point.peakMatchesCenter);
    fprintf('Measured results written to %s\n', outputDir);
end

function relativeError = check_prediction(object, kernel, predicted, cropStart)
% Direct linear-convolution sums at an evenly spaced 5-by-5 sensor lattice.
    objectSize = size(object);
    kernelSize = size(kernel);
    rr = unique(round(linspace(1, size(predicted, 1), 5)));
    cc = unique(round(linspace(1, size(predicted, 2), 5)));
    direct = zeros(numel(rr), numel(cc));
    for i = 1:numel(rr)
        fullRow = cropStart(1) + rr(i) - 1;
        rows = max(1, fullRow-kernelSize(1)+1):min(objectSize(1), fullRow);
        for j = 1:numel(cc)
            fullCol = cropStart(2) + cc(j) - 1;
            cols = max(1, fullCol-kernelSize(2)+1):min(objectSize(2), fullCol);
            product = object(rows, cols) .* kernel(fullRow+1-rows, fullCol+1-cols);
            direct(i, j) = sum(product(:));
        end
    end
    fftSamples = predicted(rr, cc);
    relativeError = norm(direct(:) - fftSamples(:)) / max([norm(direct(:)), norm(fftSamples(:)), realmin]);
    assert(relativeError < 1e-10, 'FFT prediction and independent direct-convolution samples disagree.');
end

function row = metrics_row(name, fit)
    row = struct('dataset', name, 'iterations', fit.iterations, 'converged', fit.converged, ...
        'relative_residual', fit.relativeResidual, 'residual_rms_dn', fit.residualRmsDN, ...
        'relative_gradient_mapping', fit.relativeGradientMapping, ...
        'relative_primal_dual_gap', fit.relativePrimalDualGap, 'relative_ridge', fit.relativeRidge, ...
        'native_lambda', fit.lambdaNative, 'elapsed_seconds', fit.elapsedSeconds, ...
        'operator_direct_convolution_error', fit.checks.directConvolutionRelativeError, ...
        'operator_center_impulse_error', fit.checks.centralImpulseRelativeError, ...
        'operator_adjoint_error', fit.checks.adjointRelativeError, ...
        'prediction_direct_sample_error', fit.checks.reconstructedPredictionDirectSampleError);
end

function write_metrics(outputDir, metrics)
    file = fopen(fullfile(outputDir, 'measured_metrics.csv'), 'w');
    assert(file >= 0, 'Cannot write measured_metrics.csv.');
    closeFile = onCleanup(@() fclose(file));
    fprintf(file, '%s\n', strjoin(fieldnames(metrics), ','));
    for index = 1:numel(metrics)
        values = struct2cell(metrics(index));
        fprintf(file, '%s', values{1});
        fprintf(file, ',%.12g', [values{2:end}]);
        fprintf(file, '\n');
    end
end

function write_panels(root, outputDir, scene, point)
    panelDir = fullfile(outputDir, 'panels');
    [ok, message] = mkdir(panelDir);
    assert(ok, 'Cannot create panel directory: %s', message);
    eReference = read_reference_e(root, size(scene.measurementDN));
    write_panel(panelDir, 'real_e_reference.png', eReference, 0, 1);
    write_panel(panelDir, 'real_e_measurement.png', scene.measurementDN, 0, 60);
    sceneWhite = percentile_998(scene.coefficient);
    write_panel(panelDir, 'real_e_reconstruction.png', scene.centerCoefficient, 0, sceneWhite);
    write_panel(panelDir, 'real_e_prediction.png', scene.predictionDN, 0, 60);
    write_panel(panelDir, 'real_e_residual.png', scene.residualDN, -6, 6);

    zoom = 4;
    rows = point.center(1) + (-4:4);
    cols = point.center(2) + (-4:4);
    pointWhite = percentile_998(point.measurementDN);
    write_panel(panelDir, 'real_point_psf.png', repelem(point.measurementDN, zoom, zoom), 0, pointWhite);
    write_panel(panelDir, 'real_point_target.png', repelem(point.truth, zoom, zoom), 0, 1);
    write_panel(panelDir, 'real_point_target_inset.png', repelem(point.truth(rows, cols), zoom, zoom), 0, 1);
    write_panel(panelDir, 'real_point_reconstruction.png', ...
        repelem(point.coefficient, zoom, zoom), 0, point.peakCoefficient);
    write_panel(panelDir, 'real_point_reconstruction_inset.png', ...
        repelem(point.coefficient(rows, cols), zoom, zoom), 0, point.peakCoefficient);
end

function reference = read_reference_e(root, outputSize)
% Fit the author's chart in the panel while preserving its aspect ratio.
    assetDir = fullfile(root, 'assets', 'waller_simulation');
    source = jsondecode(fileread(fullfile(assetDir, 'manifest.json')));
    path = fullfile(assetDir, source.e_target.file);
    read_verified_bytes(path, source.e_target.sha256);
    rgb = imread(path);
    assert((isa(rgb, 'uint8') || islogical(rgb)) && size(rgb, 3) == 3, ...
        'Expected an RGB reference E stored as 8-bit or bilevel pixels.');
    gray = mean(double(rgb), 3);
    if isa(rgb, 'uint8')
        gray = gray / 255;
    end
    inputSize = size(gray);
    scaledSize = round(inputSize * min(outputSize ./ inputSize));
    rr = ((1:scaledSize(1)) - 0.5) * (inputSize(1) / scaledSize(1)) + 0.5;
    cc = ((1:scaledSize(2)) - 0.5) * (inputSize(2) / scaledSize(2)) + 0.5;
    [x, y] = meshgrid(cc, rr);
    scaled = interp2(gray, x, y, 'linear', 0);
    start = floor((outputSize - scaledSize) / 2);
    reference = zeros(outputSize);
    reference(start(1) + (1:scaledSize(1)), start(2) + (1:scaledSize(2))) = scaled;
end

function white = percentile_998(values)
    levels = sort(values(:));
    index = 1 + (numel(levels) - 1) * 0.998;
    low = floor(index);
    white = levels(low) + (index-low) * (levels(ceil(index)) - levels(low));
    if white <= 0
        white = max(levels);
    end
end

function write_panel(folder, name, values, low, high)
    assert(high > low, 'Nonpositive display range for %s.', name);
    display = min(1, max(0, (values - low) / (high - low)));
    imwrite(uint8(round(255 * display)), fullfile(folder, name));
end
