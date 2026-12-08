# Preamble

The goal of this lab work is to become familiar with a simple way to harness the power of GPUs for image processing: *GLSL shaders in WebGL*.

We will be using a restricted and easy-to-learn subset of GLSL features, sufficient to implement algorithms operating on a neighborhood of a given output pixel.

We do not focus on performance and code optimization in this lab work.

# Introduction

We will be writing small programs (shaders) responsible for constructing output images pixel by pixel. The managing code providing inputs to these programs and calling them will be in JavaScript.

## GLSL quick start

Here is a bottom-up introduction to GLSL shaders.

```glsl
// set the precision of floating-point computations
precision highp float;

// input image texture
uniform sampler2D inputImage;

// texture coordinates corresponding to the current output pixel position
varying vec2 texCoord;

void main() {
  // sample the input image
  vec4 color = texture2D(inputImage, texCoord);

  // shuffle color channels and write out
  gl_FragColor = color.bgra;
}
```

* GLSL is much like C. There are functions, variables, `if`s and `for` loops. Some restrictions apply though:
  * The number of loop iterations must be known at compile time: the loop counter can only be compared with a constant, e.g. `for (int i = 0; i < 4; i++)`.
  * There is no implicit conversion between integer and floating-point types: if `foo` is a `float` or a vector, `2 * foo` does not compile, while `2.0 * foo` does.
* `float foo;` is a variable declaration of floating-point scalar type `float`.
* We will manipulate `float`-based quantities using types like `float`, `vec2`, `vec3`, and `vec4`, representing scalar, 2-, 3-, and 4-component vector data respectively.
  * Vector components can be referred to as `r`, `g`, `b`, `a`. For example, if we have a `vec4 stuff`, then `stuff.r` is its first component, `stuff.g` is its second component, and so on.
  * `stuff.rg`, `stuff.gb`, `stuff.gg` are valid `vec2` constructs consisting of the corresponding components of the variable `stuff`, while `stuff.rgb`, `stuff.bgr`, `stuff.bbb` etc. are all valid `vec3` values.
  * For vectors storing coordinates rather than colors, `x`, `y`, `z` and `w` can be used instead of `r`, `g`, `b`, `a`. This is only for readability and has no impact on the behavior of the resulting program. As we mainly operate with colors, we stick to the `rgba` notation in what follows.
* Common binary arithmetic operations (`+`, `-`, `*`, `/`) are defined for vector expressions of the same length, as well as for vector/scalar pairs. `*` and `/` perform pointwise multiplication and division. `dot(foo, bar)` returns the dot product of vectors `foo` and `bar`.
* A special global variable `texCoord` of type "`varying vec2`" specifies the current output pixel position in 0..1 normalized coordinates: `(0, 0)` is the top-left corner of the image and `(1, 1)` is its bottom-right corner. The position is the one of the pixel center: for an image of `W` pixels in width, the first component of `texCoord` varies from `0.5 / W` to `1 - 0.5 / W`. This variable is not a part of the GLSL specification: it comes from a predefined vertex shader specifically for this lab work.
* The `uniform` specifier defines variables that are read-only during shader execution. Their values are set before running the shader program.
  * `uniform sampler2D` is a variable referring to an input texture image. A shader may have multiple such variables, to read from multiple textures.
  * `texture2D()` is a function used to read pixels (`vec4` values) from a texture, and is a part of the GLSL standard. The following code is idiomatic: `vec4 inputColor = texture2D(inputTexture, texCoord);`
  * The output sampling grid and the values `texCoord` may take are fully determined by the size of the output texture bound to the shader. When the sampled position does not match the center of an input pixel, e.g. when sampling an input image of a different size, the `texture2D()` function is set to perform *bilinear interpolation* of the input pixels. There is one exception: if the program output is displayed on the screen instead of being stored to a texture (see below), the nearest input pixel is taken, without interpolation.
  * You may declare and use the `uniform vec2 pixelStep` variable containing the displacement between neighboring pixels of the *output* texture, i.e. `(1 / width, 1 / height)`. Add it to (or subtract it from) the `texCoord` variable to get the neighbor pixel coordinates: for example, `texCoord + vec2(pixelStep.x, 0.0)` is the position of the right neighbor. If declared in your shader, `pixelStep` will be automatically filled with the right value. This is not a part of the standard.
* The `void main()` function is the entry point (a shader may have other functions too). It is run for every pixel of the *output texture*.
  * `gl_FragColor` is a `vec4` variable defining the current *output* pixel color. In this work, this variable is the only way for programs to provide output. Assigning a value to this variable is the primary responsibility of `main`. `gl_FragColor` is a part of the GLSL specification.
  * In this lab work we will use 8-bit images, implying that every component of the output texture is internally stored as an 8-bit value. Consequently, `gl_FragColor` is automatically clipped to the 0..1 range and rounded to one of 256 levels when the pixel color value is written to the output texture.

For more details refer to the [GLSL ES 1.0 quick reference card](https://www.fsynth.com/pdf/webgl1_glsl_1.pdf).

## Managing code

To execute GLSL programs, a host environment is required. We use WebGL in this work: it is widely available, OS- and hardware-independent, and does not require any specific software like a compilation toolchain. Any common modern web browser supports WebGL.

The programs are embedded into an HTML document. Check `example_basic.html` and `example_with_controls.html` for reference. They can be opened in a web browser directly from the disk. An internet connection is required though: the images and the library drawing the knobs are downloaded from the web.

 * Input images are loaded using `<img>`. They are referenced using the `id` attribute (required to be unique).
 * GLSL source code is placed into `<script>` tags with `type="x-shader/x-fragment"` and unique `id` attributes.
 * The managing code, situated within a large `<script>` block, constructs programs, assigns inputs, and launches their execution. It is wrapped into a JavaScript function named `main`, which is called automatically once all the images are loaded.
 * `<input>` elements can be used to add knobs to the page, in order to control uniform variables in shader programs. They are referenced by their `id`s. The initial value of a knob and its range are set with the `value`, `data-min` and `data-max` attributes.

WebGL intricacies are abstracted through predefined functions:

 * `initialize(canvas)` sets up WebGL using a given `<canvas>` element, where the images are displayed, and turns the `<input>` elements into knobs. It has to be called first.
 * `buildProgram(shaderScriptTagId)` constructs and returns a GLSL program from the source code taken from a given `shaderScriptTagId`.
 * `makeTextureFromImage(imgTagId)` loads an image with a given id into a texture usable in programs.
 * `makeEmptyTexture(width, height)` allocates an empty texture of a given size in pixels. Such textures can be used as outputs of programs.
 * `runProgram(program, inputs, output)` executes a `program` taking an `inputs` object and storing the result to an `output` texture.
   * `inputs` is a mapping of uniform variable names to their values. The values can be textures (for `sampler2D` variables), numbers (for `float`s) or arrays (for `vec*` variables).
   * The last argument is optional. If omitted, the program output will be displayed on the screen.
 * `displayTexture(texture)` can be used to display a given texture on the screen. The texture is stretched to the size of the canvas, taking the nearest pixels without interpolation.
 * `getKnobValue(inputId)` can be used to retrieve the value of a knob added with an `<input>` tag with a given `inputId`.


# Exercise 1 (warm-up): 256 Shades of Gray

 * Write a program converting a color image into a grayscale one.
 * Try out different ways to map colors to gray values.
 * Take inspiration from `example_with_controls.html` to make the conversion parameters tunable.
 * What is the "best" way to map colors to gray? Share your observations.


# Exercise 2: Bass, Mid, Treble

![Decomposition](decomposition.svg)

Decomposing images into "base" and "details" is a common operation in many imaging algorithms. We first generate a blurred version of an input image by applying a low-pass filter. It can then be subsampled by a factor of two ("halfsampling" in the figure) with little risk of aliasing, providing a coarse-scale "base" image (low-resolution representation of the input). Subtracting the upsampled "base" from the input image provides a "details" image, containing the high-frequency component of the input.

The original input image can be reconstructed from its "base" and "details" counterparts by adding the "details" to the upsampled "base". In theory this reconstruction is perfect; in practice it is as accurate as the precision the "details" are stored with.

The decomposition into base/details can then be applied in a recursive fashion, taking "base" as a new input at every iteration. This leads to a multiscale pyramidal representation of the input, with "details" at multiple scales and a "base" image which can be as small as 1x1 pixel.

Likewise, we can reconstruct the original input from its pyramidal representation, starting from the coarse-scale "base", upsampling it, adding "details", upsampling again, etc. Also, if we apply a multiplicative factor to the details at every scale during the reconstruction, we can amplify or attenuate certain frequencies in the reconstructed image.

**Exercise**: make an "equalizer": a set of programs computing the multiscale representation of the input image and applying gains to the corresponding scales to control the amount of "bass", "mids" and "treble" in the reconstructed image.

 * Implement the base/details decomposition and reconstruction. Make sure the reconstructed image matches the input (a visual assessment is sufficient to conclude; no need to compare images numerically). When debugging, you may need to visually inspect the details image. Keep in mind that the textures can only hold values in the 0..1 range, with a precision of 8 bits: tiny rounding errors in the reconstructed image are unavoidable.
 * Perform the decomposition process recursively until the 1x1 base image is reached, then perform the reconstruction in the same way. Ensure again the reconstructed image matches the input.
 * Take inspiration from `example_with_controls.html` to apply gains to the details at different scales during the reconstruction. As there are more scales than knobs, split the scales into three groups: the finest ones are the "treble", the coarsest ones are the "bass", and the "mids" are in between.