function verify_matlab_run(outputDir)
% Verify the saved MATLAB run without depending on solver internals.
    assert(~exist('OCTAVE_VERSION','builtin'), 'Run verification in MATLAB.');
    simData = load(fullfile(outputDir, 'simulation','model_results.mat'), 'results');
    measuredData = load(fullfile(outputDir, 'measured','measured_results.mat'), 'results');
    sim = simData.results;
    measured = measuredData.results;
    scene = measured.scene;
    point = measured.point;
    assert(strcmp(sim.engine, 'MathWorks MATLAB') && strcmp(measured.engine, sim.engine));
    assert(sim.metrics.converged && sim.pointTest.converged && point.converged);
    assert(point.peakMatchesCenter && sim.pointTest.responseRelativeError < 1e-12);
    assert(scene.checks.reconstructedPredictionDirectSampleError < 1e-10);
    assert(point.checks.reconstructedPredictionDirectSampleError < 1e-10);

    geometry = measured.sceneGeometry;
    measurement = scene.measurementDN;
    kernel = scene.psfSum1;
    kernelNorm = norm(kernel(:));
    measurementNorm = norm(measurement(:));
    object = scene.coefficient * (kernelNorm / measurementNorm);
    b = measurement / measurementNorm;
    kernelSpectrum = fft2(kernel / kernelNorm, geometry.fftSize(1), geometry.fftSize(2));
    rows = geometry.cropStart(1) + (0:size(b, 1)-1);
    cols = geometry.cropStart(2) + (0:size(b, 2)-1);
    forward = real(ifft2(kernelSpectrum .* ...
        fft2(object, geometry.fftSize(1), geometry.fftSize(2))));
    residual = forward(rows, cols) - b;
    assert(norm(scene.residualDN - measurementNorm * residual, 'fro') < 1e-8);

    kernelBound = max(abs(kernelSpectrum(:)).^2);
    lambda = scene.relativeRidge * kernelBound;
    curvature = kernelBound + lambda;
    backward = adjoint(residual, kernelSpectrum, rows, cols, geometry);
    scaleGradient = adjoint(b, kernelSpectrum, rows, cols, geometry);
    projected = max(0, object - (backward + lambda * object) / curvature);
    mapping = curvature * norm(object - projected, 'fro') / norm(scaleGradient, 'fro');
    residualEnergy = sum(residual(:).^2);
    objective = (residualEnergy + lambda * sum(object(:).^2)) / 2;
    dualDenominator = residualEnergy + sum(min(0, backward(:)).^2) / lambda;
    correlation = dot(b(:), residual(:));
    dualScale = max(0, -correlation / dualDenominator);
    dualObjective = -dualScale^2 * dualDenominator / 2 - dualScale * correlation;
    gap = max(0, objective - dualObjective) / (norm(b, 'fro')^2 / 2);
    tolerance = 1e-7;
    assert(scene.certificateTolerance == tolerance);
    assert(abs(mapping-scene.relativeGradientMapping) < 1e-11);
    assert(abs(gap-scene.relativePrimalDualGap) < 1e-11);

    simError = sim.reconstruction - sim.truth;
    psnr = -20 * log10(norm(simError, 'fro') / sqrt(numel(simError)));
    shape = sim.truth >= 0.5;
    estimate = sim.reconstruction >= 0.5;
    iou = nnz(shape & estimate) / nnz(shape | estimate);
    assert(abs(psnr - sim.metrics.reconstructionPSNR) < 1e-11);
    assert(iou == sim.metrics.shapeIoUAtHalf);

    file = fopen(fullfile(outputDir,'measured','verification.txt'), 'w');
    assert(file >= 0);
    cleanup = onCleanup(@() fclose(file));
    fprintf(file, 'MathWorks MATLAB %s (%s)\n', version, computer);
    fprintf(file, 'Simulated E: %.12g dB PSNR, %.12g IoU, %d iterations\n', ...
        psnr, iou, sim.metrics.iterations);
    fprintf(file, 'Simulated point: %d iterations, impulse response relative error %.12g\n', ...
        sim.pointTest.iterations, sim.pointTest.responseRelativeError);
    fprintf(file, 'Measured point: %d iterations, centered peak row %d col %d\n', ...
        point.iterations, point.peakLocation(1), point.peakLocation(2));
    fprintf(file, 'Measured E: %d iterations, %d before current segment\n', ...
        scene.iterations, scene.startingIterations);
    fprintf(file, 'Relative gradient mapping: %.12g (independent %.12g)\n', ...
        scene.relativeGradientMapping, mapping);
    fprintf(file, 'Relative primal-dual gap: %.12g (independent %.12g)\n', ...
        scene.relativePrimalDualGap, gap);
    fprintf(file, 'Certificate tolerance: %.12g\n', tolerance);
    fprintf(file, 'Relative residual: %.12g\n', norm(residual(:)));
    fprintf(file, 'Residual RMS DN: %.12g\n', measurementNorm * norm(residual(:)) / sqrt(numel(b)));
    fprintf(file, 'Direct convolution sample check: %.12g\n', ...
        scene.checks.reconstructedPredictionDirectSampleError);
    assert(scene.converged && max([mapping, gap, scene.relativeGradientMapping, ...
        scene.relativePrimalDualGap]) <= tolerance, ...
        'The T0045 scene has not satisfied both convergence criteria.');
    fprintf('Verified all four MATLAB experiments and both T0045 certificates.\n');
end

function result = adjoint(values, spectrum, rows, cols, geometry)
    padded = zeros(geometry.fftSize);
    padded(rows, cols) = values;
    transformed = real(ifft2(conj(spectrum).*fft2(padded)));
    result = transformed(1:geometry.objectSize(1), 1:geometry.objectSize(2));
end