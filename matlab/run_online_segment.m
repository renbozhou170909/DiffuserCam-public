function run_online_segment(maxSeconds, maxIterations)
% Run one bounded MATLAB Online command, continuing only this run's checkpoints.
    assert(~exist('OCTAVE_VERSION','builtin'), 'Use the official MathWorks MATLAB Online session.');
    if nargin < 1
        maxSeconds = 620;
    end
    if nargin < 2
        maxIterations = 12000;
    end
    validateattributes(maxSeconds, {'numeric'}, {'scalar','real','finite','positive'});
    validateattributes(maxIterations, {'numeric'}, {'scalar','real','finite','integer','positive'});
    projectDir = fileparts(mfilename('fullpath'));
    runDir = fullfile(projectDir, 'online_run');
    if ~isfolder(runDir)
        mkdir(runDir);
    end
    diary(fullfile(runDir, 'run.log'));
    diary on;
    logging = onCleanup(@() diary('off'));
    fprintf('MATLAB Online | %s | %s | JVM available: %d | %s\n', ...
        version, computer, usejava('jvm'), char(datetime('now','TimeZone','UTC')));

    simDir = fullfile(runDir, 'simulation');
    if ~isfolder(simDir)
        temporary = tempname(runDir);
        simulated = run_diffusercam_model(temporary);
        assert(simulated.metrics.converged && simulated.pointTest.converged, ...
            'One of the simulation experiments failed to converge.');
        [ok, message] = movefile(temporary, simDir);
        assert(ok, 'Simulation publication failed: %s', message);
        fprintf('Simulation point and E complete.\n');
    end

    segments = dir(fullfile(runDir, 'segment_*'));
    segments = segments([segments.isdir]);
    [~, order] = sort({segments.name});
    segments = segments(order);
    previousFile = '';
    if ~isempty(segments)
        previousFile = fullfile(runDir, segments(end).name, 'measured_results.mat');
        previous = load(previousFile, 'results');
        assert(strcmp(previous.results.engine, 'MathWorks MATLAB') && ...
            strcmp(previous.results.runtime, version), 'Checkpoint runtime mismatch.');
        if previous.results.scene.converged
            fprintf('T0045 already met both criteria. Run export_online_results.\n');
            return
        end
    end
    temporary = tempname(runDir);
    measured = run_diffusercam_measured(temporary, maxIterations, previousFile, maxSeconds);
    assert(measured.point.converged && measured.point.peakMatchesCenter, ...
        'The measured point test did not converge to a centered peak.');
    scene = measured.scene;
    fprintf('Segment %d complete | cumulative iterations %d | %.3f s | mapping %.12g | gap %.12g | converged %d\n', ...
        numel(segments)+1, scene.iterations, scene.elapsedSeconds, ...
        scene.relativeGradientMapping, scene.relativePrimalDualGap, scene.converged);
    segmentDir = fullfile(runDir, sprintf('segment_%04d', numel(segments)+1));
    assert(~isfolder(segmentDir), 'A simultaneous run created the same checkpoint.');
    [ok, message] = movefile(temporary, segmentDir);
    assert(ok, 'Checkpoint publication failed: %s', message);
    if scene.converged
        fprintf('Both criteria met. Run export_online_results.\n');
    else
        fprintf('Checkpoint saved. Run run_online_segment again to continue.\n');
    end
end
