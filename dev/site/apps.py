"""Content for every Aether app's README and GitHub Pages site (alpha 0.1).

One entry per repository. Feature status is taken from dev/docs/reality/STATUS.md
and the product roadmaps ("newer" = on alpha-0.1 but not in the last release;
"retired" = no longer built or listed; "unreleased" = has a page but no download): "works" = shipped in source and exercised, "progress" =
source candidate or partial, "planned" = roadmap only. Keep it honest; update this
file, then run build_pages.py.
"""

RELEASE = "Alpha 0.1"
TAG = "v0.1.0-alpha.1"
ORG = "JenkinsRobotics"

# Shown on every app: what being an Aether app gives you.
SUITE = [
    ("Runs on its own", "Open an app on one machine and work locally. Your files stay on your disk in open, documented formats.", "works", "local install today · downloadable desktop app planned"),
    ("Or on your own server", "Point the apps at an Aether Studio server — a Mac Studio in the office or a rack of machines — and the whole team works from one place.", "works", ""),
    ("Any device", "Every app is a web app first, so laptops, desktops and tablets connect through a browser — no install on the client.", "works", "desktop downloads planned"),
    ("Built-in AI", "Connect ChatGPT, Claude or Gemini once in Studio. Each app's AI advisor edits your open document with the app's own tools — and AI is never required to open or play your work.", "works", ""),
    ("PDM and version control", "Versions, branches, releases and obsolescence for every document, with a visual version graph and restore.", "works", ""),
    ("Multi-user", "One account across every app, shared workspaces, permissions, comments and tasks.", "works", "real-time co-editing in progress"),
    ("Command line and MCP", "Every agent tool is also a CLI command and an MCP tool, with scoped grants, revision guards and retry receipts.", "works", ""),
    ("Open source", "Apache-2.0. Own your tools, your files and your server.", "works", ""),
]

APPS = [
    dict(
        id="cad", ai_status="works", name="Aether CAD", repo="Aether-CAD",
        line="3D parametric parts, assemblies and production drawings.",
        alt="An open alternative to SolidWorks, Onshape and Shapr3D.",
        h1=("Parametric CAD,", "open and agent-ready."),
        tagline="design it, change it, make it",
        release_label="0.1.0",
        desktop_release="desktop-v0.1.0",  # Offline test installers; hardware-test limits are in the release notes.
        lede="Sketch a profile, add features and edit the history. Aether CAD uses its own feature model and an Open CASCADE geometry kernel. The standalone app and hosted editor share the same modeling code.",
        what=[
            "Aether CAD is a feature-based 3D modeller for mechanical parts. You draw constrained sketches, turn them into solids with features like Extrude, Revolve, Sweep and Loft, and keep a full parametric history you can roll back, reorder and edit at any point.",
            "Geometry is computed locally by the Aether engine using Open CASCADE. Aether owns the document, selection, references and history; the kernel performs the exact operations. STEP exports preserve solid geometry.",
        ],
        works=[
            ("Constrained sketching", "Lines, arcs, circles, ellipses, conics and fit splines with free end tangents. Dimensions, geometric constraints, whole-entity Fix and connected-region selection."),
            ("Extrude, fully featured", "Blind, symmetric, through-all, up to next / face / part / vertex, signed end offsets, draft, thin walls, independent ends and multi-region profiles with holes."),
            ("Revolve, Sweep, Loft, Shell", "Directional and symmetric revolve extents, native sweep and loft, shell, Hole, Draft, fillet and chamfer, patterns, Booleans, mirror and part transform/copy."),
            ("Editable history", "Roll back, suppress, reorder and edit any feature; live native previews with Cancel/Apply; undo/redo; strict rebuild errors you can recover from."),
            ("Exact import and export", "Import STEP, IGES and BREP solids and STL/OBJ/PLY/OFF meshes (with closed-mesh-to-solid conversion). Export exact STEP and STL."),
            ("Inspect and analyse", "Measurements, angular inspection, capped section views and native volume interference between bodies."),
            ("Rendering presets", "Rendering and environment presets for presenting parts in the viewport."),
            ("Model Studio interface", "The shared Aether interface: a transparent document header, floating resizable side cards, a separate tool tray, saved layouts and themes — the same in every app."),
        ],
        progress=[
            ("Assemblies", "Mates against the native solver — fastened, revolute and prismatic today; the full joint set, limits, nested assemblies and BOM are next."),
            ("References that survive edits", "Stable face and edge identity through upstream dimension changes, splits and merges."),
            ("Fluid previews on big parts", "Revision-aware incremental evaluation, measured against cold rebuilds."),
            ("Variables and configurations", "Expressions, units and configuration tables driving parts and assemblies."),
        ],
        planned=[
            ("Production drawings", "Associative views, dimensions, tolerances, sections, title blocks and PDF/DXF output that update with the model."),
            ("Sheet metal and frames", "Flanges, bends, flat patterns, frame profiles and cut lists."),
            ("Surface modelling", "Surface authoring, continuity, trim, stitch and thicken."),
            ("Release and manufacturing", "Released BOMs and drawings, rendering, simulation and CAM integrations."),
        ],
        ai=[
            "Inspect a part's features and exact faces, then create rectangle, circle and polygon sketches and extrude or revolve them.",
            "Preview and change extrusion depth, Up-to-next end offsets and revolve extents; suppress, restore and reorder features.",
            "Every edit rebuilds through the native kernel and lands in the normal history and save flow — undo works exactly as if you had clicked it.",
        ],
        ai_example="“Create a 40 × 20 mm rectangle on the XY plane and extrude it 5 mm.”",
        shots=[
            ("cad-examples.jpg", "Example models that come with the app, each with its full feature history"),
            ("cad-robot.jpg", "Spherical inspection robot: 22 parts, 224 sketches and features"),
            ("cad-roadster.jpg", "Studio roadster: lofted body, swept exhausts, wheels on revolute mates"),
        ],
        studio_extra="Parts and assemblies live in Drive with versions, branches and releases; teammates review the same model, comment on it and pick up tasks.",
        roadmap=[
            ("Alpha 0.1", "Part modelling", "Sketching, the core solid features, editable history, exact STEP exchange and agent tools."),
            ("Alpha 0.2", "Assemblies", "The full mate set, robust references and configurations."),
            ("Beta", "Drawings and release", "Associative production drawings, BOMs and release workflows; desktop download."),
        ],
    ),
    dict(
        id="animation", ai_status="planned", name="Aether Animation", repo="Aether-Animation",
        line="Animatronics and rig control: model, rehearse and operate physical mechanisms.",
        alt="An open alternative to Bottango.",
        h1=("Define the rig,", "rehearse the motion."),
        tagline="from digital rig to physical motion",
        lede="Aether Animation focuses on animatronics, physical rig control and their digital representation. Its intended workflow is to import a mechanism, define joints and limits, map and calibrate actuators, rehearse motion, operate hardware and inspect feedback. Digital avatar agents and VTuber presentation belong to the separately planned Aether Avatar application. Hardware qualification and measured-state digital-twin workflows remain incomplete in this alpha.",
        what=[
            "Aether Animation returns to its original animatronics scope: a physical mechanism and its digital rig. Parts, joints, limits and actuator mappings define movement; poses, clips, timelines and live controls define operation. CAD supplies geometry; Animation owns rig and motion semantics.",
            "The digital-twin direction distinguishes requested, simulated and measured hardware state. Feedback availability must be explicit; a preview or wire-protocol acknowledgement is not proof of measured motion. Aether Avatar owns digital-character presentation and agent interaction; shared control contracts can connect the products through target-specific mappings.",
        ],
        works=[
            ("One animation engine", "Rigs with mates, joint limits and relations; kinematics (including DH chains); pose resolution, validation and evaluation in a renderer-independent engine."),
            ("The .anima format", "Mechanism rigs and scenes saved in a versioned, documented format with validation and migration; existing character filenames remain supported."),
            ("Headless show playback", "Scenes play without the editor: clips, poses, waits, event gates, variables and branches, loops and deterministic parallel tracks."),
            ("Hardware wire protocol", "A versioned wire protocol with a simulator and serial transport, so output can be proven before it reaches a servo."),
            ("Web workspace", "The animation workspace on the shared Aether interface: viewport, pose panel, mate and relation dialogs and a timeline."),
            ("Model Studio interface", "The shared Aether interface: a transparent document header, floating resizable side cards, a separate tool tray, saved layouts and themes — the same in every app."),
        ],
        progress=[
            ("Rig and joint authoring", "Typed joint editing, placement and handles directly in the viewport."),
            ("Keyframe editing", "Editable keys and ranges, curves, interpolation and auto-key on the timeline."),
            ("Hardware output", "Actuator mapping with inversion, neutral and limits, and explicit arm/disarm with failsafe."),
        ],
        planned=[
            ("Servo and controller drivers", "Hobby servos and PCA9685 first, then steppers, DYNAMIXEL and custom channels."),
            ("Audio and display sync", "Coordinate sound and physical display cues with mechanism motion, including animatronic lip-sync timing."),
            ("Rig puppeteering", "Map live controller input to mechanism controls and record it onto tracks, with layering and smoothing."),
            ("Advanced motion", "Pose blending, look-at, inverse kinematics and velocity-aware motion planning."),
            ("Digital-twin feedback", "Compare requested, simulated and measured joint state, with calibration, connection health and stale-feedback indicators."),
        ],
        ai=[
            "The AI advisor comes to Animation through the same tool contract as every Aether app: inspect the rig, pose it and key it, with normal undo.",
            "AI is an authoring aid only: saved animation never requires an AI model to play, on screen or on hardware.",
        ],
        ai_example="“Blink both eyes twice over one second, then turn the head 20° to the left.”",
        studio_extra="Mechanism documents, scenes and media can live in Drive; the team shares rigs and reviews motion together. Hardware deployment and feedback are separately qualified capabilities.",
        roadmap=[
            ("Alpha 0.1", "Engine and format", "The animation engine, .anima files, headless playback and the wire protocol with its simulator."),
            ("Alpha 0.2", "Author on the timeline", "Rig, joint and keyframe editing in the web workspace."),
            ("Beta", "First qualified rig", "Actuator mapping, calibration, arm/disarm and live output to real hardware, with measured feedback where supported."),
        ],
    ),
    dict(
        id="map", ai_status="works", name="Aether Map", repo="Aether-Map",
        line="Projection mapping and unattended show playback on Raspberry Pi players.",
        alt="An open alternative to MadMapper and Resolume.",
        h1=("Map light onto anything,", "then walk away."),
        tagline="author in the browser · play on a Pi",
        lede="Warp video, shaders and effects onto real buildings, sets and props in the browser, perform it live with faders and MIDI, then deploy the show to Raspberry Pi players that run it unattended — even with the network unplugged.",
        what=[
            "Aether Map is projection mapping and show control. You build scenes of mapped surfaces, put media, shaders and effects on their timelines, and preview exactly what each projector will show.",
            "Outputs bind explicitly to scenes, so a show plays the same in rehearsal and on site. Players download the show, cache it, and switch to updates atomically — a failed update never breaks the running show.",
        ],
        works=[
            ("Surfaces and masks", "Quads, curves and shapes with corner warp, welded corners, masks and cutouts, cube and box groups, and precise numeric controls."),
            ("Scenes and timelines", "Per-surface timelines, a reusable media pool, cue tracks and an audio mixer that belongs to the timeline."),
            ("Effects and shaders", "An effects library and shaders with parameter motion, body modulation and a visual gallery."),
            ("Perform live", "Full-window performance faders with automation takeover, locks and undo, and MIDI controllers with feedback."),
            ("Raspberry Pi players", "A Wi-Fi setup wizard, pairing, authorised deployment and offline playback with atomic, retrying updates."),
            ("Remote player control", "See what each player is running, take over its output live, send updates and switch scenes from hotkeys."),
            ("Baked shows", "Render a scene to one video so a small player only has to play it."),
            ("Exports", "Show ZIP and wireframe SVG exports with the exact document and referenced media."),
            ("Model Studio interface", "The shared Aether interface: a transparent document header, floating resizable side cards, a separate tool tray, saved layouts and themes — the same in every app."),
        ],
        progress=[
            ("More receivers", "Android TV receiver, QR pairing and more reliable live casting."),
            ("3D pose mapping", "Three linked faces posed in 3D, including inside room corners."),
            ("Online assets and keying", "Online visual libraries and green-screen keying."),
            ("Hardware qualification", "Physical Pi boot, Wi-Fi, output and power-loss acceptance."),
        ],
        planned=[
            ("Edge blending", "Soft-edge blending across overlapping projectors."),
            ("Audio-reactive visuals", "Drive effects from live audio."),
            ("Show-wide sync", "One timeline across projection, animation, lighting and audio."),
        ],
        ai=[
            "Inspect a show, create scenes and surfaces, size and rotate surfaces, place pool assets on tracks, move and edit clips — on the open show with normal undo and autosave, or on saved shows through the CLI and MCP.",
            "Agents can request a read-only calibration mask of a scene; composition is evaluated as data, so changes are verifiable.",
        ],
        ai_example="“Create a surface named Front wall, size it to 800×450 at 100,150, and place the Red asset on its video track.”",
        newer="live takeover, the on-screen player menu, scene hotkeys and baked shows",
        shots=[
            ("map-cube.jpg", "Three generators mapped onto the faces of a cube, in front of a projected wall"),
            ("map-grid.jpg", "The same scene as a mapping grid, for lining up the projector"),
        ],
        studio_extra="Shows and media live in Drive; Studio pairs and deploys players across the venue network and tracks which show each output runs.",
        roadmap=[
            ("Alpha 0.1", "Author and play", "Surfaces, timelines, effects, live performance controls and offline Pi playback."),
            ("Alpha 0.2", "More outputs", "Android TV, QR pairing, live casting and qualified Pi hardware."),
            ("Beta", "Multi-projector", "Edge blending and show-wide synchronisation."),
        ],
    ),
    dict(
        id="sketch", ai_status="works", name="Aether Sketch", repo="Aether-Sketch",
        line="Pixel painting and vector drawing in one sketchbook.",
        alt="An open alternative to Autodesk SketchBook, Adobe Fresco and Affinity Designer.",
        h1=("Paint it, draw it,", "in one sketchbook."),
        tagline="pixels and paths, one file",
        lede="Sketch is where an idea starts, before CAD. Paint with pencils, inks and airbrushes in the Pixel workspace, draw clean editable shapes in the Vector workspace, and keep both in the same drawing.",
        what=[
            "Aether Sketch has two workspaces on one file. Pixel paints on real pixel layers with stamped brushes; Vector makes paths you can reshape, combine and export. The workspace you are in decides what a stroke becomes, and a layer of the right kind is added when you need one.",
            "Aether Vector, once planned as a separate illustration app, is now Sketch's Vector workspace.",
        ],
        works=[
            ("Pixel brushes", "14 presets — pencils, inks, markers, charcoal, chalk, crayon, airbrushes — with size, opacity, flow, spacing, softness and paper grain, plus smudge, eraser and flood fill."),
            ("Pixel selections", "Rectangle, ellipse, freehand, polygon and magic wand; add, subtract, intersect, invert; move, scale, rotate, skew and flip what you selected."),
            ("Vector drawing", "Pen, node editing, corner tool, knife, a 13-shape library, Booleans and Divide, gradients, dashes, arrowheads and line width profiles."),
            ("Text", "Editable text in a box or along a path."),
            ("Layers with depth", "Opacity and blend modes, clipping and mask layers, blur, shadow and glow, adjustment layers and merge down."),
            ("Drawing guides", "Ruler, ellipse and French curve; mirror, quad and radial symmetry; 1-, 2- and 3-point and fisheye perspective; isometric grid; steady and predictive stroke; canvas rotation."),
            ("Motion", "Flipbook frames with onion skin and playback, animated PNG and video export, and time-lapse recording."),
            ("Artboards and symbols", "Several named artboards in one drawing, and symbols whose copies follow when you redraw the original."),
            ("Open files", "Import SVG and PSD. Export SVG, PDF, PNG, JPEG, WebP, OpenRaster for GIMP and Krita, and PSD."),
        ],
        progress=[
            ("Pen, tablet and Safari", "Built and tested in Chrome with a mouse. Pen pressure, iPad and Safari still need testing on real devices."),
        ],
        planned=[
            ("Pen tilt and wet brushes", "Brushes that respond to tilt, and paint that mixes on the canvas."),
            ("Softer selections", "Feathered edges, cut and paste between layers, and perspective distort."),
            ("Live shapes", "Rounded corners and library shapes that stay adjustable, and a drag-to-merge shape builder."),
            ("Markup", "Annotate CAD parts, maps and documents from Drive."),
        ],
        ai=[
            "Agents inspect the drawing, manage layers, draw rectangles, ellipses, paths and text, transform and style shapes, delete and undo — each batch validated and saved through the normal flow.",
            "Locked and hidden content is protected from agent edits.",
        ],
        ai_example="“Draw a blue rectangle and an orange circle on Layer 1.”",
        studio_extra="Drawings live in Drive beside the parts and shows they explain, with versions and comments.",
        roadmap=[
            ("Alpha 0.1", "Vector sketching", "Pens, shapes, layers, path operations and SVG exchange."),
            ("In development", "Pixel and Vector together", "Painting, selections, layer effects, guides, flipbooks and PSD — on the alpha-0.1 branch now."),
            ("Next", "Pen and touch", "Pressure, tilt, tablets and Safari, tested on real devices."),
        ],
        newer="pixel painting, layer effects, flipbooks, artboards and PSD files",
        shots=[
            ("sketch-car.jpg", "A car sketch on separate colour, line-art and highlight layers"),
            ("sketch-perspective.jpg", "A street drawn with the two-point perspective guide"),
            ("sketch-symmetry.jpg", "An ornament drawn once and repeated by radial symmetry"),
        ],
    ),
    dict(
        id="io", ai_status="works", name="Aether IO", repo="Aether-IO",
        line="Wiring diagrams, schematics and circuit boards for motion hardware.",
        alt="For the electronics inside the machines you animate.",
        h1=("The electronics behind", "every moving part."),
        tagline="controllers · signals · wiring",
        lede="Aether IO is where the electronics live. Wire controllers, sensors and servos pin to pin, draw the schematic, lay out a two-layer board and export the files a board house asks for — all in one document.",
        what=[
            "Wiring, Schematic, PCB and System are workspaces on the same .aetherio file, so a net you name in the schematic is the net you route on the board. Boards such as the ESP32, Arduino Nano, Raspberry Pi and PCA9685 come built in, and you can make your own.",
            "Checks look for wiring mistakes such as voltage mismatches and shorts to ground. They are rule checks, not circuit simulation, which is still planned.",
        ],
        works=[
            ("Wiring diagrams", "Drag from pin to pin; wires follow devices, route around them and hop over crossings, with tags, colours, gauges and numbers. Export PDF, SVG, a wire list and a parts list."),
            ("Your own boards", "A built-in library plus boards you make from an IO list, with part numbers and KiCad symbol import and export."),
            ("Schematics", "Net labels, power ports, values and electrical rule checks, with KiCad netlist and SPICE export."),
            ("PCB layout", "Two-layer boards with footprints, ratsnest, manual routing, vias, copper pours, silkscreen, parts on both sides and live design-rule checks."),
            ("Fabrication files", "Gerber X2, drill, pick-and-place and BOM in one zip, with a built-in Gerber viewer."),
            ("System diagrams", "P&ID, block and data-flow diagrams on an endless canvas, with ISA-style instrument symbols and line types."),
            ("Design review", "One list of what is not ready: rule checks, missing part numbers, unrouted nets and a power budget for each supply rail."),
        ],
        progress=[
            ("Fabrication proof", "The Gerber files are tested in software but have not been through a board house. Check them in a separate viewer before you order."),
            ("Agent in Studio", "The agent commands work in the app, from the command line and over MCP; the Studio server does not run them on saved files yet."),
        ],
        planned=[
            ("Circuit simulation", "DC and transient results from a validated solver."),
            ("Faster routing", "Autorouting, push-and-shove and custom board outlines."),
            ("KiCad boards", "Import and export of KiCad board files."),
            ("Firmware in the loop", "Run microcontroller code against the same circuit."),
            ("Harness wiring", "Cable harnesses and a 3D preview with Aether CAD."),
        ],
        ai=[
            "Agents read and check a design, add devices and wires, manage sheets, and place, route and pour on the PCB. In the app, each command is one undo step.",
        ],
        ai_example="“Add a PCA9685 servo driver and wire channels 0–3 to the head servos.”",
        studio_extra="Circuits and your own board library live in Drive next to the CAD parts and animations they connect.",
        roadmap=[
            ("Alpha 0.1", "Interface draft", "The workspace and workflow, ready for review."),
            ("In development", "Wiring to PCB", "Wiring, schematics, boards, checks and fabrication files — on the alpha-0.1 branch now."),
            ("Next", "Simulate", "Circuit simulation, and a first board made from exported files."),
        ],
        newer="the wiring, schematic, PCB and fabrication tools described here",
        shots=[
            ("io-servo-rig.jpg", "An ESP32 and PCA9685 driving six head servos, wired pin to pin"),
            ("io-cooling-loop.jpg", "A cooling-water loop drawn in the System workspace, with its wire list below"),
        ],
    ),
    dict(
        # No release or artwork yet: page only, borrowed Studio icon, not listed on the other apps' pages.
        id="lab", unreleased=True, art="studio", ai_status="planned", name="Aether Lab", repo="Aether-Lab",
        line="Learn how neural networks and AI work.",
        alt="See an idea, change it live, then prove you understood it.",
        h1=("Learn AI by", "seeing, touching and testing it."),
        tagline="see it · touch it · prove it",
        lede="Aether Lab is an interactive way to learn AI. Each lesson shows you an idea, lets you change it live, and ends with a measured challenge. It runs on your own computer, with no account.",
        what=[
            "Nine courses and 66 lessons start with a single neuron and work up to image networks, spiking neurons, memory and robot control. You watch every neuron light up while you change what goes in.",
            "Some lessons run real networks in your browser: the handwriting reader, the network trainer, the worm that plays Snake and the image demos. Others, such as the chatbot, image generation and self-driving car, are simplified simulations built to explain an idea, not trained AI models.",
        ],
        works=[
            ("Nine courses", "Foundations and factory logic, classic and modern AI, control, spiking neurons, memory, scaling, mazes, games and robotics."),
            ("Train your own network", "Choose the layers, the data and the learning rule, press Train and watch the boundary bend. Save the result or export it."),
            ("Read handwriting", "Draw a digit and see which of the network’s neurons and connections respond."),
            ("Play with a worm’s brain", "A 19-neuron network plays Snake. Switch neurons off and see what it can no longer do."),
            ("Open your own network", "Drop in an ONNX, PyTorch or safetensors file to see its layers, weights and size. Files are read, never run."),
            ("Student workspace", "Notes, progress and saved networks stay on your computer."),
        ],
        progress=[
            ("Desktop app", "The Mac app has been built and run on one Apple Silicon Mac. Intel Mac and Windows have not been built, and no installer is published."),
        ],
        planned=[
            ("Run networks you open", "Today you can see an opened network’s structure, but not run it."),
            ("More file types", "Keras and TFLite networks."),
            ("Editable code", "Change a lesson’s code and see the result."),
        ],
        ai=[], ai_example="", studio_extra="",
        roadmap=[
            ("Now", "Courses and simulators", "All nine courses are in the alpha-0.1 branch."),
            ("Next", "A download anyone can run", "Publish the shared packages and the first installers."),
            ("Later", "Your own networks and code", "Run opened networks and edit lesson code."),
        ],
        shots=[
            ("lab-train-network.jpg", "A small network trained in the browser to separate two spirals"),
            ("lab-handwriting.jpg", "A network reading a handwritten 1, with its strongest connections"),
            ("lab-worm-brain.jpg", "A 19-neuron worm brain playing Snake, shown firing live"),
        ],
    ),
    dict(
        id="vector", retired=True, ai_status="planned", name="Aether Vector", repo="Aether-Vector",
        line="Vector illustration and graphic design.",
        alt="An open alternative to Adobe Illustrator and Affinity Designer.",
        h1=("Artwork that stays sharp", "at any size."),
        tagline="logos · icons · diagrams · artwork",
        lede="Aether Vector will be the suite's illustration app for logos, icons, diagrams and artwork. It is planned for after the first release; this alpha holds the app shell and shares the vector foundation already working in Aether Sketch.",
        what=[
            "Aether Vector is the professional illustration tool of the suite: precise paths, typography, symbols and export for print and screen.",
            "Its geometry comes from the shared Aether sketch foundation — the same paths, Booleans and contours used by Sketch, Map and CAD — so artwork moves between apps without conversion.",
        ],
        works=[
            ("App shell", "The application frame on the shared Aether interface, ready for the editor."),
            ("Shared vector foundation", "Paths, curves, Booleans and contours, proven in Aether Sketch."),
            ("Model Studio interface", "The shared Aether interface: a transparent document header, floating resizable side cards, a separate tool tray, saved layouts and themes — the same in every app."),
        ],
        progress=[],
        planned=[
            ("Illustration editor", "Pen, shapes, gradients, strokes and appearance stacks."),
            ("Typography", "Text on paths, font outlining and type controls."),
            ("Symbols and libraries", "Reusable symbols, swatches and shared libraries across a team."),
            ("Export", "SVG, PDF and raster export for print and screen."),
        ],
        ai=[
            "Vector will use the same agent tool contract as Sketch: inspect, draw, style and transform with normal undo.",
        ],
        ai_example="“Turn this logo into a one-colour icon set at 16, 24 and 32 px.”",
        studio_extra="Brand assets and libraries will live in Drive, shared and versioned across the team.",
        roadmap=[
            ("Alpha 0.1", "App shell", "The application frame and shared vector foundation."),
            ("After 1.0", "Illustration editor", "The full editor, typography and export."),
        ],
    ),
    dict(
        id="studio", ai_status="works", name="Aether Studio", repo="AetherStudio",
        line="Your team's server: accounts, shared files, versions and live collaboration.",
        alt="Aether Drive, accounts and PDM — on your own hardware.",
        h1=("Your company's", "design server."),
        tagline="one server · every app · every device",
        lede="Aether Studio runs on your own hardware — a Mac Studio in the office or a farm of servers — and gives every Aether app one place for accounts, files, versions, AI connections and live collaboration. Aether Drive ships inside it.",
        what=[
            "Aether Studio is the server behind the Aether apps. It hosts the apps, stores every document with full version history, manages accounts and permissions, and connects your AI providers once for every app.",
            "It is built for performance first: a native server designed for hundreds of simultaneous live connections on modest hardware, with Raspberry Pi players and any browser as clients.",
        ],
        works=[
            ("Aether Drive", "My files, Shared, Recycle bin, workspaces and organisations; drag-and-drop upload, previews and an Admin Center."),
            ("Versions and branches", "Branch storage, a visual version graph, releases and obsolescence, restore and recovery for every document."),
            ("Accounts and sharing", "One sign-in across every app, account preferences, permissions and shared workspaces."),
            ("Comments and tasks", "Discuss a document and assign work beside it."),
            ("AI connections", "Connect ChatGPT, Claude or Gemini once under Plugins → My connections; every app's AI advisor uses it."),
            ("CLI and MCP", "A native agent bridge with scoped grants, explicit receipts and revision-guarded commands for every app."),
            ("Player deployment", "Pairs and deploys Aether Map shows to Raspberry Pi players."),
            ("Model Studio interface", "The shared Aether interface: a transparent document header, floating resizable side cards, a separate tool tray, saved layouts and themes — the same in every app."),
        ],
        progress=[
            ("Concurrent editing", "Real-time co-editing inside each app, with conflict handling on branches."),
            ("Company network", "A trusted company-network address for every device on site."),
            ("Scale", "Measured performance for hundreds of live connections."),
        ],
        planned=[
            ("Desktop downloads", "Each app as a downloadable desktop app, standalone or connected."),
            ("Approvals", "Review and release approval workflows with audit history."),
            ("Fleet", "Set up, update and monitor players and controllers across sites."),
        ],
        ai=[
            "Studio owns the connection to your AI provider and grants each app's agent only the tools that app exposes.",
            "Every agent operation is scoped, revision-checked and recorded with a receipt, and the same tools are available from the command line and MCP.",
        ],
        ai_example="aether-agent run map.scene.create --operation-id create-side-scene < scene.json",
        studio_extra="",
        roadmap=[
            ("Alpha 0.1", "Server and Drive", "Native server, Drive, accounts, versions, comments, AI connections and the agent bridge."),
            ("Alpha 0.2", "Live together", "Concurrent editing and the company-network address."),
            ("Beta", "Downloads and approvals", "Desktop apps, approvals and fleet management."),
        ],
    ),
]
