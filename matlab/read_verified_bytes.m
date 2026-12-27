function bytes = read_verified_bytes(path, expectedSha256)
% Read a staged input and check its SHA-256 against the asset manifest.
    file = fopen(path, 'rb');
    assert(file >= 0, 'Cannot open %s', path);
    cleanup = onCleanup(@() fclose(file));
    bytes = fread(file, Inf, '*uint8');
    if exist('OCTAVE_VERSION', 'builtin')
        actual = hash('sha256', char(bytes.'));
    elseif usejava('jvm')
        hasher = javaMethod('getInstance', 'java.security.MessageDigest', 'SHA-256');
        hasher.update(typecast(bytes, 'int8'));
        digest = typecast(hasher.digest(), 'uint8');
        actual = lower(reshape(dec2hex(digest, 2).', 1, []));
    else
        assert(isunix, 'A JVM is required for SHA-256 on this platform.');
        quote = char(39);
        quotedPath = [quote strrep(char(path), quote, [quote char(34) quote char(34) quote]) quote];
        [status, checksum] = system(['sha256sum < ' quotedPath]);
        assert(status == 0, 'SHA-256 utility failed for %s.', path);
        match = regexp(checksum, '^[a-fA-F0-9]{64}', 'match', 'once');
        assert(~isempty(match), 'Unexpected SHA-256 response for %s.', path);
        actual = lower(match);
    end
    assert(strcmpi(actual, expectedSha256), 'SHA-256 mismatch: %s', path);
end
