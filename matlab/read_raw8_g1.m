function [green, raw] = read_raw8_g1(path, geometry, expectedSha256)
% Read the first green plane of a packed BGGR frame into double precision.
    height = geometry.height;
    width = geometry.width;
    assert(strcmp(geometry.format, 'BGGR RAW8') && geometry.row_stride_bytes == width && ...
        all(mod([height, width], 2) == 0), 'Expected packed BGGR RAW8 with even dimensions.');
    bytes = read_verified_bytes(path, expectedSha256);
    assert(numel(bytes) == width * height, 'Wrong RAW length: %s', path);
    % The file is row-major. G1 lies at odd MATLAB rows and even columns.
    raw = reshape(bytes, width, height).';
    green = double(raw(1:2:end, 2:2:end));
end
