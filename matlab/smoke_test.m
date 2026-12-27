function smoke_test()
% Offline integrity and solver check. No Waller PSF, hardware or file output.
    here = fileparts(mfilename('fullpath'));
    inputs = fullfile(here, 'assets', 'measured_t0045');
    manifest = jsondecode(fileread(fullfile(inputs, 'manifest.json')));
    assert(~manifest.background_removed && manifest.exposure_code == 45);
    point = read_raw8_g1(fullfile(inputs, manifest.point.file), ...
        manifest.geometry, manifest.point.sha256);
    scene = read_raw8_g1(fullfile(inputs, manifest.scene.file), ...
        manifest.geometry, manifest.scene.sha256);
    assert(isequal(size(point), [320 400]) && isequal(size(point), size(scene)));
    assert(sum(scene(:)) > 0 && sum(point(:)) > 0);
    charts = fullfile(here, 'assets', 'waller_simulation');
    assets = jsondecode(fileread(fullfile(charts, 'manifest.json')));
    read_verified_bytes(fullfile(charts, assets.e_target.file), assets.e_target.sha256);

    % Same 4-by-4 point averaging and ridge as run_diffusercam_measured.
    b = reshape(mean(mean(reshape(point, 4, 80, 4, 100), 1), 3), 80, 100);
    h = b / sum(b(:));
    impulse = zeros(size(b));
    impulse(41,51) = 1;
    assert(norm(diffusercam_forward(impulse, h) - h, 'fro') < 1e-12);
    fit = reconstruct_lensless(h, b, 1e-7, 4000);
    [~, idx] = max(fit.coefficient(:));
    assert(fit.converged && idx == sub2ind(size(b), 41, 51));
    fprintf('OK: RAW 033 + 073, E chart, forward crop and measured point peak (41,51).\n');
    fprintf('This check does not run the scene reconstruction or simulations.\n');
end
