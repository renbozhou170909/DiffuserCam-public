function encoded = diffusercam_forward(object, psf)
% DiffuserCam intensity model: linear convolution cropped to the sensor.
% The reference PSF sample is at floor(size(psf)/2) + 1.
    assert(ismatrix(object) && isequal(size(object), size(psf)), ...
        'The object and PSF must have the same 2-D grid.');
    rows = floor(size(psf, 1) / 2) + (1:size(object, 1));
    cols = floor(size(psf, 2) / 2) + (1:size(object, 2));
    fullResponse = conv2(object, psf, 'full');
    encoded = fullResponse(rows, cols);
end
