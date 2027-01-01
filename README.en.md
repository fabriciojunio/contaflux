# Contaflux

*[Leia em português](README.md)*

Counts the vehicles that pass on a road, from a fixed-camera video. Each car is tracked frame by frame and counted only
once, the moment it crosses a line drawn on the scene. Besides the total, the program separates by direction, classifies by
size and estimates speed.

Coursework for Image and Signal Processing, by Fabrício Júnio Almeida Dias, Camila Pereira Raimundo, Luan Padilha Miranda and
Kauã Limão Nunes.

**To install and use it step by step, see [TUTORIAL.md](TUTORIAL.md)** (in Portuguese). If you just want to see it running, you
can download `Contaflux.exe` from [releases](https://github.com/fabriciojunio/contaflux/releases/latest) and double-click it,
with nothing to install.

```
python -m contaflux --menu      # pick the video from the list and mark the line with the mouse
python -m contaflux rodovia.mp4 # counts a highway video
python -m contaflux 0           # counts live from the camera
python -m contaflux             # demo, no video needed
```

The five sample videos are not in the repository, to keep it light. One command downloads them:

```
python baixar_videos.py
```

The first four are from a fixed camera with the road well framed, which is the case the method was made for, and in them the line
lands in the right place by itself. The fifth, `05-rodovia-urbana`, is a high and distant shot: only the lower part of the frame has
vehicles with enough pixels to be recognized, and the automatic count is well below what goes by. It stayed in the collection on
purpose, as the counterexample for the limit described in "Known limitations"; to count on it you need to mark the line by hand over a
single lane.

A window opens showing the counting line, a box around each tracked vehicle, the trail of its movement and the score in the corner. The
box changes color the moment the vehicle is counted. Space pauses, `q` quits.

## The three modes, in practice

### Highway video

Any file OpenCV opens will do: mp4, avi, mkv. Film from a footbridge, a high window or an overpass, with the phone resting on something
steady.

```
contaflux rodovia.mp4
contaflux rodovia.mp4 --csv passagens.csv --gravar anotado.mp4
```

What matters is that the camera does not move. The whole method assumes a fixed background, and handheld video breaks that.

### Live camera

```
contaflux 0            # default camera
contaflux 1            # second camera, if there is one
```

Leave the scene empty for the first few seconds: that is the time the model takes to learn what the background looks like with no cars.
Meanwhile the score shows "aprendendo o fundo" ("learning the background").

On Windows, the program tries Media Foundation, then DirectShow and finally the system default, and only accepts the backend that really
delivers a frame. Many webcams open on Media Foundation, turn the light on and return no image at all; checking only whether the camera
"opened" would leave the program stuck on a black screen without explaining why.

### No video at all

```
contaflux                              # demo on screen
contaflux --salvar-demo rodovia.mp4    # saves the scene as a file
contaflux rodovia.mp4                  # and counts on top of it
```

The demo uses a synthetic scene with a known answer, so at the end it prints whether the count matched the right number. It is the fastest
way to check that the installation works.

## Why a counting line, and not presence on screen

Counting how many objects appear in the image looks like the obvious path and does not work. The number goes up and down as vehicles enter
and leave the frame, and a car stopped inside the scene is counted forever.

Crossing a line solves this: the vehicle is counted the moment it crosses, only once, and the side it came from gives the direction. It is the
same principle as the inductive loop buried in the asphalt.

The crossing is detected by the sign of the cross product between the line and the center of the object. The sign says which side the point is
on; a change of sign between two consecutive frames means the line was crossed in between.

## Two ways of finding the vehicle

The system has two detectors, and the difference between them is the question each one asks.

**Background subtraction** asks *"did this move?"*. There is nothing to download, it runs on any machine and it is fast. On a clean road the
answer is good enough, because the only thing that moves is a vehicle. Elsewhere it is not: in a harbor video it marked containers, cranes and
reflections on the water; in a video with open sky, it marked clouds. All of them are real movement, and none is a car.

**Recognition** asks *"is this a car?"*. It uses a trained YOLO model, and with it buildings, trees, sky, clouds and pedestrians stop appearing
in the count, which is where background subtraction gets it wrong the most. It also gives the vehicle type, instead of inferring size from the
number of pixels.

Two caveats measured on the sample videos, because "recognizes" does not mean "always gets it right":

- **A roadside object that looks like a vehicle still gets in.** In the highway video, the variable message sign on the shoulder is marked as a
  bus or truck in every frame. It does not affect the count because it is stationary and never crosses the line, but it is there, with a box and
  an identifier.
- **The vehicle type is often wrong from the front and from far away.** In that same video, 6 of the 35 vehicles counted came out as "truck" and,
  looking frame by frame, they are cars. COCO's `truck` class is broad and catches station wagons, SUVs and even cars seen from the front. **The
  count does not depend on this**: size is extra information, and in both modes it is the weakest part.

```
contaflux via.mp4                      # uses recognition if it is installed
contaflux via.mp4 --detector movimento # forces background subtraction
pip install ultralytics                # this is what enables recognition
```

The price of recognition is real: the package and the model add up to hundreds of megabytes, and without a graphics card it is slow. Measured in this
project, the nano model takes 0.16 seconds per frame and the large one 1.32, which on a three-thousand-frame video is the difference between nine and
seventy-one minutes. That is why it is optional, and why the executable does not include it: without the package, the program says so and uses
background subtraction.

Mind the license: Contaflux is MIT, but the `ultralytics` package and the YOLO models are AGPL-3.0. They are not shipped in this repository. Anyone
installing the recognition mode for their own use is free to do so; anyone distributing it, or offering a product built on it as a service, must follow
the AGPL or hold the commercial license.

## How it works, in four stages

**1. Background subtraction.** The camera is fixed, so everything that changes between frames is movement. The model used is MOG2, which represents each
pixel as a mixture of Gaussians instead of a single value. This matters in a real scene: an asphalt pixel under the shadow of a swaying tree switches
between two tones all the time, and a single-value model would report movement on every swing.

**2. Shape filter.** From what is left, only regions with an area and proportion compatible with a vehicle count. This is what discards flying leaves,
rain, sensor noise and lane markings.

**3. Tracking.** Each object gets an identifier that survives between frames, by proximity of its center. Without it, the same car would be counted once
per frame, and a video at thirty frames per second would give thirty cars for every car that went by. Tracking tolerates the vehicle disappearing for a
few frames behind a pole or another vehicle, which keeps it from coming back as a new object and being counted twice.

**4. Counting.** The change of sign of the cross product, with the requirement that the target has already been seen for a few frames and that the
crossing happens inside the drawn stretch, not on the infinite extension of the line.

## The shadow problem, and why it was expensive

This part is worth telling because it was the hardest bug in the project, and the kind of bug that does not look like one.

MOG2 marks with 255 what it thinks is an object and with 127 what it thinks is a shadow. Shadow is the worst artifact for this count: it sticks to the
vehicle and turns two cars in neighboring lanes into a single blob, which lowers the count in dense traffic. The obvious solution is to cut everything
below 200 and throw the shadow away. That is what the first version did, and it worked.

Until the case that breaks it showed up: a dark gray car on gray asphalt. To MOG2, a region darker than the background and with the same color **is** the
definition of a shadow, so it marked the whole car with 127 and the cut erased the vehicle. It did not exist for the rest of the system. The count simply
skipped it, with no warning, no exception, nothing strange on screen.

The first suspicion was the tracker swapping identities. Measuring frame by frame, the object never reached the tracker: it was already missing from the
mask.

The solution uses both masks, each for what it knows:

- The 255-only mask gives the objects with normal contrast. Since the shadow was left out, neighboring vehicles stay apart.
- The mask with 127 and 255 gives the candidate regions. A region of this mask with almost no strong pixel inside is nobody's shadow: it is a dark vehicle,
  and it counts. A real shadow is born attached to the vehicle that casts it, so it falls in the same region that already has strong pixels and is discarded.

## Calibration, and why the threshold is so low

The variance threshold decides how much a pixel has to stand out from the background to count as movement. The OpenCV default is 16, and the documentation
suggests values of that order. Here it is 3.

The reason is that the texture of the asphalt is fixed and the background model learns it, so what is left of the pixel's variance is almost only sensor
noise, and the threshold does not need to cover more than that. With 40, the count got 8 cases out of 12 right; the value 3 is the largest one that passes the
whole sweep.

The obvious question is whether such a low threshold starts counting noise as vehicles. Two cases exist in the suite exactly to answer that: an empty scene,
which has to return zero, and a scene with three times the noise, which has to return the right number. What holds the noise is not the threshold, it is the
area filter together with the morphology.

The low threshold has a real cost, and it showed up in the suite: a six percent change in the brightness of the scene, which is what a cloud passing in front
of the sun does, is enough for every pixel to stand out from the model at once. The whole frame becomes movement and there is nothing to track. That is why
brightness is leveled before the subtraction, by the ratio between the reference brightness and that of the current frame. The measurement uses the median, not
the mean, because a white truck entering the frame would pull the mean and make the correction darken the whole scene because of a single vehicle.

## Validation

A real highway video only lets you say that the number "looks right", unless someone sits down and counts by hand. That is why validation uses synthetic
scenes with a known answer: we decide how many vehicles go by, how big, in which direction and at what speed.

The scenes reproduce on purpose what gets in the way in real video: textured background, sensor noise, lighting changes, a shadow following each vehicle, and
vehicles of different sizes, colors and speeds. A scene that is too clean would make the tests pass without saying anything.

The expected answer is calculated from the trajectories, not from the number of vehicles created: whoever enters too late and does not reach the line before the
video ends is not part of the expected count.

```
pytest                    # the whole suite
pytest -m "not lento"     # without the video validations, for use while working
```

### How far it holds

The parameters were tuned on the scenes of the test suite, so getting those right says little. A [separate study](RESISTENCIA.md) (in Portuguese) uses other scenes and
worsens one condition at a time, with 240 vehicles per point:

![Crossings found and correct counts as noise, light and spacing get worse](estudos/resistencia.svg)

- **Changing light** did not get in the way, not even with a 30% swing in brightness.
- **Vehicles very close together** merge, and the count falls short: with 6 frames between one and the next, it finds 81%.
- **High noise** makes the counter invent vehicles: with a deviation of 16 gray levels, 24% of the counts never happened. It is the most dangerous error, because the
  number still looks reasonable.

### Checking it on your video

Given a CSV with `segundo` (second) and `sentido` (direction) annotated by a person, the program compares crossing by crossing and gives the instant of each error:

```
contaflux rua.mp4 --fita fita.png          # image of the line over time, to annotate faster
contaflux rua.mp4 --gabarito anotado.csv   # found, correct, missed and invented
```

## Installation

```
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

Requires Python 3.10 or later. The only dependencies are NumPy and OpenCV.

## Usage

| Option | What it does |
|---|---|
| `--perfil rodovia\|urbano` | scene calibration (highway or urban) |
| `--linha x1,y1,x2,y2` | where the counting line is |
| `--metros N` | how many meters of road fit in the width of the frame; turns speed on |
| `--csv arquivo` | saves the crossings to a spreadsheet |
| `--json arquivo` | saves the full report |
| `--gravar arquivo.mp4` | saves the annotated video |
| `--gabarito arquivo.csv` | checks crossing by crossing against an annotated answer |
| `--tolerancia N` | seconds accepted between the count and the annotated answer |
| `--fita arquivo.png` | saves the finish strip: one column per frame, only the line |
| `--mascara` | shows the movement mask alongside |
| `--sem-janela` | processes in batch, with no interface |
| `--largura N` | shrinks the video before processing |
| `--salvar-demo arquivo.mp4` | saves the synthetic scene as a video |
| `--menu` | picks the video from the folder list |
| `--desenhar-linha` | marks the line with two mouse clicks |
| `--linha-fixa` | does not deduce the line; uses the vertical one in the middle |

In the window, space pauses and `q` quits.

### Where to place the line

There are three ways, in this order of preference:

**1. Let the program deduce it.** That is what happens when you say nothing. It watches for a few seconds, sees where vehicles pass and where they are going, and
places the line perpendicular to the direction of traffic. This is what makes the system work on a video nobody calibrated before.

**2. Draw it with the mouse.** `--desenhar-linha` opens the first frame and you mark two clicks. This is the way when you want to count only one lane, or when the
automatic deduction got it wrong.

**3. Give it in numbers.** Four coordinates in pixels, to repeat exactly the same measurement later:

```
contaflux rodovia.mp4 --linha 400,100,400,600
contaflux rodovia.mp4 --linha 0,350,1280,350     # horizontal, camera from above
```

The line is a segment, not an infinite line: a vehicle passing outside the drawn stretch is not counted, with a tolerance of 5% of the length at each end. The crossing
is calculated by the intersection of the trajectory between the two observed centers and the line. Touching it and going back to the same side is not a crossing; the
event is only confirmed when the center reaches the other side. This makes it possible to ignore the lane in the opposite direction, by placing the line over the lane you
care about and leaving a margin between that lane and the ends of the segment.

### Large video

Phone video can be 1920 pixels wide. By default the program shrinks it to 960 to reduce the processing cost. Small objects may lose detail with this reduction; check the
count at the chosen resolution. To keep the original width, use `--largura 99999`.

### Speed

Converting pixels to meters needs a reference measured on the scene, and there is no way to guess it from the image. That is why it is explicit: `--metros 30` means that the
width of the frame covers thirty meters of road. Without this option the program counts normally and leaves the speed blank, which is better than making up a scale nobody
measured.

This scale is the same for the whole frame. It assumes that the conversion between pixels and meters is roughly constant in the region used and that the reported FPS represents
the intervals between frames. The implementation does not rectify perspective or use variable timestamps to estimate speed. An oblique or distant camera may give wrong
kilometers per hour even with a correct count. The available speed validation is synthetic; measuring in the field requires an independent reference and calibration of the scene.

The slope of the trajectory is estimated with Theil-Sen, the median of the slopes between all pairs of points, not with least squares. The reason is how the tracker fails: when two
vehicles touch, the boxes become one and the center jumps. The median of the slopes reduces the influence of a few jumps, but a corrupted point takes part in many pairs; a minority of
bad points does not guarantee a correct estimate. This robustness limit is also discussed in the
[Theil-Sen estimator documentation](https://scikit-learn.org/stable/modules/linear_model.html#theil-sen-estimator-generalized-median-based-estimator).

## Known limitations

They are real, and they are here because measuring without saying where it fails is not worth much.

**The camera must be fixed.** The whole method assumes the background does not move. A handheld camera, a pole shaking on a windy day or any change of framing invalidates the background
model.

**The scene must start empty.** Whatever is standing still in the frame during the first few seconds is learned as scenery and stops existing for the count. A car parked inside the frame
when the program starts will not be counted when it leaves.

**Without recognition, classification by size is the weakest part, and do not trust it under strong perspective.** In background subtraction mode, motorcycles, cars and trucks are separated by
area in the image. The limits are anchored to the median vehicle of each video, which corrects the difference between cameras but not the difference *within* one video: with a low camera, the
same car takes up three times more pixels when it gets close than when it appears at the back of the frame. In a highway video where almost everything was a car, ten of the twenty-three came
out as trucks.

Solving this by area would require calibrating the perspective of the scene, correcting the area by vertical position before classifying. It is not done, and it did not need to be: with
`pip install ultralytics` the type comes from recognition, which can tell a car from a truck without depending on its size in the image. **The count does not depend on this** in either mode: size
is extra information, and under strong perspective, inferred from area alone, it is bad information.

**A vehicle that is too small in the frame escapes recognition.** In an aerial view, or with the camera very far from the road, a car has a few dozen pixels and the model does not recognize it.
That is why the line goes where vehicles are already large.

**A shadow with no owner may become a vehicle.** The rule that recovers dark vehicles treats as an object any region of movement with no high-contrast pixel. A vehicle's shadow is born attached to
it and is discarded for that reason, but a shadow cast by something outside the frame, such as a large cloud or a building, would fall under the rule. It did not show up in the tests, but it is the
weak point of the method.

**Long occlusion breaks identity.** If a vehicle stays hidden for more frames than the profile tolerates, it comes back as a new object. In stopped traffic, this becomes a double count.

**Validation is synthetic.** It is exact, which real video does not allow without manual counting, but a synthetic scene does not have everything a real video has: rain, headlights at night,
reflections on wet ground, a motorcycle going between two cars. The parameters were tuned on this generator; its hits are not an independent measure of generalization. The
[validation protocol](VALIDACAO.md) (in Portuguese) separates the software checks from the evaluation on annotated real videos.

## Structure

```
src/contaflux/
  deteccao.py       background subtraction and shape filters
  deteccao_yolo.py  vehicle recognition, when the package is installed
  rastreio.py       identity of the objects between frames
  contagem.py       line geometry and counting rule
  pipeline.py       ties the stages together and records the crossings
  perfis.py         calibration by scene type
  porte.py          motorcycle, car and truck classification
  velocidade.py     estimate from the trajectory
  sugestao.py       works out by itself where the line should go
  selecao.py        drawing the line with the mouse
  menu.py           choosing the video from the list
  cena.py           generator of synthetic scenes with a known answer
  video.py          reading from file and camera
  desenho.py        visual annotation
  relatorio.py      CSV, JSON and summary
  avaliacao.py      crossing by crossing check against the annotated answer
  fita.py           image of the line over time
  cli.py            command line

baixar_videos.py    downloads the collection of sample videos
empacotar.py        builds the executable
estudos/            resistance study and its chart
docs/adr/           architecture decisions
```

## License

MIT.
