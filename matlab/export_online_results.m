function export_online_results()
% Verify converged cloud results and prepare the download archive.
    assert(~exist('OCTAVE_VERSION','builtin'), 'Use the official MathWorks MATLAB Online session.');
    projectDir = fileparts(mfilename('fullpath'));
    runDir = fullfile(projectDir, 'online_run');
    simDir = fullfile(runDir, 'simulation');
    sim = load(fullfile(simDir, 'model_results.mat'), 'results');
    segments = dir(fullfile(runDir, 'segment_*'));
    segments = segments([segments.isdir]);
    [~, order] = sort({segments.name});
    segments = segments(order);
    assert(~isempty(segments), 'No measured reconstruction checkpoints exist.');

    summary = zeros(numel(segments), 6);
    lastIteration = 0;
    for k = 1:numel(segments)
        source = fullfile(runDir, segments(k).name);
        checkpoint = load(fullfile(source, 'measured_results.mat'), 'results');
        measured = checkpoint.results;
        scene = measured.scene;
        assert(strcmp(measured.engine, 'MathWorks MATLAB') && strcmp(measured.runtime, version));
        assert(scene.startingIterations == lastIteration && scene.history(1,1) == 0 && ...
            abs(scene.history(1,2) - 0.5) < 1e-12 && abs(scene.history(1,3) - 1) < 1e-12, ...
            'Checkpoint chain is broken or the initial object was not zero.');
        lastIteration = scene.iterations;
        summary(k,:) = [k scene.startingIterations lastIteration scene.elapsedSeconds ...
            scene.relativeGradientMapping scene.relativePrimalDualGap];
    end
    assert(scene.converged && max([scene.relativeGradientMapping scene.relativePrimalDualGap]) <= 1e-7, ...
        'Both T0045 criteria must pass before export.');

    stage = tempname(runDir);
    mkdir(stage);
    [ok, message] = copyfile(simDir, fullfile(stage, 'simulation'));
    assert(ok, '%s', message);
    [ok, message] = copyfile(source, fullfile(stage, 'measured'));
    assert(ok, '%s', message);
    measured.scene.segmentCount = numel(segments);
    results = measured;
    save(fullfile(stage,'measured','measured_results.mat'), 'results', '-v7');
    verify_matlab_run(stage);
    publish_diffusercam_results(stage, fullfile(stage,'simulation'), ...
        fullfile(stage,'measured'), sim.results, measured);
    segmentTable = array2table(summary, 'VariableNames', ...
        {'segment','start_iterations','end_iterations','cumulative_seconds','relative_gradient_mapping','relative_primal_dual_gap'});
    writetable(segmentTable, fullfile(stage,'segments.csv'));
    [ok, message] = copyfile(fullfile(runDir, 'run.log'), stage);
    assert(ok, '%s', message);
    type(fullfile(stage,'measured','verification.txt'));

    output = fullfile(projectDir, 'DiffuserCam_MATLAB_Online_results.zip');
    assert(~isfile(output), 'Result archive already exists.');
    zip(output, {'matlab_results','simulation','measured','segments.csv','run.log'}, stage);
    fprintf('Download %s\n', output);
end
