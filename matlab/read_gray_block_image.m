function image = read_gray_block_image(assetDir, asset, factor)
% Verify an RGB source image and average nonoverlapping blocks in grayscale.
    path = fullfile(assetDir, asset.file);
    read_verified_bytes(path, asset.sha256);
    rgb = imread(path);
    assert(isa(rgb, 'uint8') && size(rgb, 3) == 3, 'Expected an 8-bit RGB asset.');
    gray = mean(double(rgb), 3) / 255;
    [height, width] = size(gray);
    assert(all(mod([height, width], factor) == 0), 'Invalid block-average factor.');
    blocks = reshape(gray, factor, height / factor, factor, width / factor);
    image = reshape(mean(mean(blocks, 1), 3), height / factor, width / factor);
end
