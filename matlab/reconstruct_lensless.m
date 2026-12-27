function [result, checks] = reconstruct_lensless(psfDN, measurementDN, relativeRidge, maxIterations, geometry, initialCoefficient, maxSeconds)
% Solve the nonnegative ridge inverse problem with a finite sensor crop.
% An optional geometry specifies objectSize, fftSize and the one-based cropStart
% in the full convolution. The default uses a sensor-sized object.
% An optional initialCoefficient is in the original object intensity units.
% maxSeconds is an optional wall-clock limit for one solver segment.
    if nargin < 7
        maxSeconds = Inf;
    end
    assert(ismatrix(psfDN) && isequal(size(psfDN), size(measurementDN)), ...
        'The PSF and measurement must be 2D arrays of the same size.');
    assert(isreal(psfDN) && isreal(measurementDN) && all(isfinite(psfDN(:))) && ...
        all(isfinite(measurementDN(:))), 'PSF and measurement must be finite and real.');
    assert(isscalar(relativeRidge) && isfinite(relativeRidge) && relativeRidge > 0, ...
        'The relative ridge weight must be positive.');
    assert(isscalar(maxIterations) && isfinite(maxIterations) && ...
        maxIterations >= 1 && maxIterations == fix(maxIterations), 'Invalid iteration limit.');
    kernelNorm = norm(psfDN(:));
    measurementNorm = norm(measurementDN(:));
    assert(kernelNorm > 0 && measurementNorm > 0, 'PSF and measurement must have nonzero norms.');
    kernel = psfDN / kernelNorm;
    if nargin < 5 || isempty(geometry)
        checks = check_operator(kernel);
        operator = make_operator(kernel);
    else
        operator = make_expanded_operator(kernel, size(measurementDN), geometry);
        checks = check_expanded_operator(kernel, operator);
    end
    b = measurementDN / measurementNorm;
    fftBound = max(abs(operator.spectrum(:)).^2);
    lambda = relativeRidge * fftBound;
    globalCurvature = fftBound + lambda;
    step = 1 / globalCurvature;
    startGradient = apply_operator(operator, b, true);
    gradientScale = max(norm(startGradient(:)), realmin);
    objectiveScale = 0.5 * sum(b(:).^2);
    tolerance = 1e-7;
    checkEvery = 100;
    % History columns: iteration, normalized objective, relative gradient
    % mapping and relative primal-dual gap.
    history = nan(ceil(maxIterations / checkEvery) + 2, 4);
    logged = 1;
    change = zeros(operator.objectSize);
    forwardChange = zeros(size(b));
    if nargin < 6 || isempty(initialCoefficient)
        x = change;
        ax = forwardChange;
    else
        validateattributes(initialCoefficient, {'numeric'}, {'real','finite','nonnegative'});
        assert(isequal(size(initialCoefficient), operator.objectSize), ...
            'The initial coefficients must match the object grid.');
        x = initialCoefficient * (kernelNorm / measurementNorm);
        ax = apply_operator(operator, x, false);
    end
    [objective, relativeMapping, relativeGap] = certificate( ...
        operator, x, ax - b, b, lambda, step, gradientScale, objectiveScale);
    history(1,:) = [0, objective, relativeMapping, relativeGap];
    momentum = 1;
    previousCurvature = globalCurvature;
    timer = tic;
    for iteration = 1:maxIterations
        % The FFT bound is dominated by the DC component. Try a larger
        % step and use the exact curvature along the proposed displacement.
        curvature = max(lambda, 0.85 * previousCurvature);
        while true
            momentumRatio = curvature / previousCurvature;
            newMomentum = (1 + sqrt(1 + 4 * momentumRatio * momentum^2)) / 2;
            extrapolation = (momentum - 1) / newMomentum;
            z = x + extrapolation * change;
            az = ax + extrapolation * forwardChange;
            gradient = apply_operator(operator, az - b, true) + lambda * z;
            next = max(0, z - gradient / curvature);
            aNext = apply_operator(operator, next, false);
            displacement = next - z;
            response = aNext - az;
            if curvature >= globalCurvature || sum(response(:).^2) <= ...
                    (curvature - lambda) * sum(displacement(:).^2)
                break
            end
            curvature = min(globalCurvature, 2 * curvature);
        end
        change = next - x;
        forwardChange = aNext - ax;
        if sum((z(:) - next(:)) .* change(:)) > 0
            newMomentum = 1;
        end
        x = next;
        ax = aNext;
        momentum = newMomentum;
        previousCurvature = curvature;

        timeLimitReached = toc(timer) >= maxSeconds;
        if iteration == 1 || mod(iteration, checkEvery) == 0 || ...
                iteration == maxIterations || timeLimitReached
            [objective, relativeMapping, relativeGap] = certificate( ...
                operator, x, ax - b, b, lambda, step, gradientScale, objectiveScale);
            logged = logged + 1;
            history(logged,:) = [iteration, objective, relativeMapping, relativeGap];
            if mod(iteration, 1000) == 0 || timeLimitReached
                fprintf('  iter %5d  objective %.8g  mapping %.3g  gap %.3g\n', ...
                    iteration, objective, relativeMapping, relativeGap);
            end
            if (relativeMapping <= tolerance && relativeGap <= tolerance) || timeLimitReached
                break
            end
        end
    end

    predictionDN = measurementNorm * ax;
    residualDN = predictionDN - measurementDN;
    result = struct('coefficient', x * (measurementNorm / kernelNorm), ...
        'predictionDN', predictionDN, 'residualDN', residualDN, ...
        'relativeResidual', norm(residualDN(:)) / measurementNorm, ...
        'residualRmsDN', norm(residualDN(:)) / sqrt(numel(b)), ...
        'relativeGradientMapping', relativeMapping, 'relativePrimalDualGap', relativeGap, ...
        'certificateTolerance', tolerance, 'converged', ...
        relativeMapping <= tolerance && relativeGap <= tolerance, 'iterations', iteration, ...
        'elapsedSeconds', toc(timer), 'relativeRidge', relativeRidge, ...
        'lambdaConditioned', lambda, 'lambdaNative', lambda * kernelNorm^2, ...
        'fftLipschitzBound', fftBound, 'objective', objective, 'history', history(1:logged,:));
end

function operator = make_operator(kernel)
% Embed around the FFT origin, with index 1 representing zero lag.
    [height, width] = size(kernel);
    padded = zeros(2 * height, 2 * width);
    rows = mod((0:height-1) - floor(height / 2), 2 * height) + 1;
    cols = mod((0:width-1) - floor(width / 2), 2 * width) + 1;
    padded(rows, cols) = kernel;
    spectrum = fft2(padded);
    operator = struct('objectRows', rows, 'objectCols', cols, 'objectSize', size(kernel), ...
        'measurementRows', rows, 'measurementCols', cols, ...
        'spectrum', spectrum, 'adjointSpectrum', conj(spectrum), 'paddedSize', size(padded));
end

function operator = make_expanded_operator(kernel, measurementSize, geometry)
% Embed kernel and object at the top left so FFT indices match conv2(full).
    validateattributes(geometry.objectSize, {'numeric'}, {'real','finite','integer','positive','numel',2});
    validateattributes(geometry.fftSize, {'numeric'}, {'real','finite','integer','positive','numel',2});
    validateattributes(geometry.cropStart, {'numeric'}, {'real','finite','integer','positive','numel',2});
    objectSize = double(geometry.objectSize(:).');
    fftSize = double(geometry.fftSize(:).');
    cropStart = double(geometry.cropStart(:).');
    fullSize = objectSize + size(kernel) - 1;
    assert(all(fftSize >= fullSize), 'FFT grid must contain the full linear convolution.');
    cropEnd = cropStart + measurementSize - 1;
    assert(all(cropEnd <= fullSize), 'Crop exceeds the full linear convolution.');
    spectrum = fft2(kernel, fftSize(1), fftSize(2));
    operator = struct('objectRows', 1:objectSize(1), 'objectCols', 1:objectSize(2), ...
        'objectSize', objectSize, 'measurementRows', cropStart(1):cropEnd(1), ...
        'measurementCols', cropStart(2):cropEnd(2), 'spectrum', spectrum, ...
        'adjointSpectrum', conj(spectrum), 'paddedSize', fftSize);
end

function y = apply_operator(operator, x, adjoint)
    padded = zeros(operator.paddedSize);
    if adjoint
        padded(operator.measurementRows, operator.measurementCols) = x;
        spectrum = operator.adjointSpectrum;
        rows = operator.objectRows;
        cols = operator.objectCols;
    else
        padded(operator.objectRows, operator.objectCols) = x;
        spectrum = operator.spectrum;
        rows = operator.measurementRows;
        cols = operator.measurementCols;
    end
    response = real(ifft2(spectrum .* fft2(padded)));
    y = response(rows, cols);
end

function checks = check_operator(kernel)
    testKernel = [2, 1, 0, 2; 3, 0, 1, 0; 2, 1, 4, 3];
    testInput = reshape(sin(1:12), size(testKernel));
    full = conv2(testInput, testKernel, 'full');
    expected = full(2:4, 3:6);
    computed = apply_operator(make_operator(testKernel), testInput, false);
    convError = norm(computed(:) - expected(:)) / norm(expected(:));

    operator = make_operator(kernel);
    [height, width] = size(kernel);
    delta = zeros(height, width);
    delta(floor(height / 2) + 1, floor(width / 2) + 1) = 1;
    psfResponse = apply_operator(operator, delta, false);
    impulseError = norm(psfResponse(:) - kernel(:)) / norm(kernel(:));

    x = reshape(sin((1:numel(kernel)) * 0.7), height, width);
    y = reshape(cos((1:numel(kernel)) * 0.35), height, width);
    ax = apply_operator(operator, x, false);
    aty = apply_operator(operator, y, true);
    left = sum(ax(:) .* y(:));
    right = sum(x(:) .* aty(:));
    adjointError = abs(left - right) / max([1, abs(left), abs(right)]);
    assert(max([convError, impulseError, adjointError]) < 1e-10, ...
        'Padded convolution or its adjoint failed validation.');
    checks = struct('directConvolutionRelativeError', convError, ...
        'centralImpulseRelativeError', impulseError, 'adjointRelativeError', adjointError);
end

function checks = check_expanded_operator(kernel, operator)
% Compute a direct shift-and-add convolution for impulses on the real grid.
    objectSize = operator.objectSize;
    kernelSize = size(kernel);
    center = floor(objectSize / 2) + 1;
    fullSize = objectSize + kernelSize - 1;
    delta = zeros(objectSize);
    delta(center(1), center(2)) = 1;
    full = zeros(fullSize);
    rows = center(1) + (0:kernelSize(1)-1);
    cols = center(2) + (0:kernelSize(2)-1);
    full(rows, cols) = kernel;
    expected = full(operator.measurementRows, operator.measurementCols);
    impulse = apply_operator(operator, delta, false);
    impulseError = norm(impulse(:) - expected(:)) / norm(kernel(:));

    positions = [1, 1; objectSize; max(center - [7 11], 1); min(center + [11 5], objectSize)];
    weights = [0.7; -0.15; -0.2; 0.35];
    for k = 1:size(positions, 1)
        row = positions(k, 1);
        col = positions(k, 2);
        delta(row, col) = delta(row, col) + weights(k);
        rows = row + (0:kernelSize(1)-1);
        cols = col + (0:kernelSize(2)-1);
        full(rows, cols) = full(rows, cols) + weights(k) * kernel;
    end
    expected = full(operator.measurementRows, operator.measurementCols);
    computed = apply_operator(operator, delta, false);
    convError = norm(computed(:) - expected(:)) / max(norm(expected(:)), norm(kernel(:)));

    x = reshape(sin((1:prod(objectSize)) * 0.7), objectSize);
    measurementSize = [numel(operator.measurementRows), numel(operator.measurementCols)];
    y = reshape(cos((1:prod(measurementSize)) * 0.35), measurementSize);
    ax = apply_operator(operator, x, false);
    aty = apply_operator(operator, y, true);
    left = sum(ax(:) .* y(:));
    right = sum(x(:) .* aty(:));
    adjointError = abs(left - right) / max([1, abs(left), abs(right)]);
    assert(max([convError, impulseError, adjointError]) < 1e-10, ...
        'Expanded linear convolution, a center impulse or the adjoint failed validation.');
    checks = struct('directConvolutionRelativeError', convError, ...
        'centralImpulseRelativeError', impulseError, 'adjointRelativeError', adjointError);
end

function [objective, mapping, gap] = certificate(operator, x, residual, b, lambda, ...
        step, gradientScale, objectiveScale)
% The Fenchel dual bound uses the best nonnegative multiple of the residual.
    backward = apply_operator(operator, residual, true);
    gradient = backward + lambda * x;
    gradientMapping = (x - max(0, x - step * gradient)) / step;
    mapping = norm(gradientMapping(:)) / gradientScale;
    residualEnergy = sum(residual(:).^2);
    objective = 0.5 * (residualEnergy + lambda * sum(x(:).^2));
    denominator = residualEnergy + sum(min(backward(:), 0).^2) / lambda;
    correlation = sum(b(:) .* residual(:));
    dualScale = max(0, -correlation / max(denominator, realmin));
    dual = -0.5 * dualScale^2 * denominator - dualScale * correlation;
    assert(objective - dual >= -1e-10, 'Invalid primal-dual certificate.');
    gap = max(0, objective - dual) / objectiveScale;
end
