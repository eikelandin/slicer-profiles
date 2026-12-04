# What the presets do

The presets are Bambu Studio user presets for the Bambu Lab H3C. Each one inherits a stock H3C preset by name and stores only the values set here; everything else shows as inherited, so vendor updates still reach you. The data lives in `config/h3c.json` and `config/filaments.json`, and the tables on this page are generated from it (`src/docs.py`). Every preset is listed by name in [catalog.md](catalog.md).

## What the presets aim for

The presets keep Bambu's H3C tuning and change only what a print style or a spool needs. No preset sets a speed, an acceleration, a fan value or a flow limit, so prints run as fast as with Bambu's stock presets. The presets don't slow prints down for quality.

- The filament presets replace the generic temperatures and density with the maker's numbers for that spool.
- Strong costs print time and filament for more walls, denser infill and thicker shells, so parts take more load.
- MM-Support costs print time and filament for filament changes and the prime tower. In return, the part's underside prints on a solid interface that it doesn't bond to.

## What is in each zip

<!-- generated: zips -->

| Zip | Print presets | Filament presets | License |
|---|---|---|---|
| `bambu` (Bambu Studio) | 12 | 17 | CC0-1.0 |

<!-- end generated -->

There are no printer presets: choose the stock `Bambu Lab H3C <size> nozzle` printer and pick the print and filament presets. OrcaSlicer has no H3C profiles yet; its zip returns once a stable OrcaSlicer release ships them.

## Print presets

Each style changes only the keys below on the stock default print preset of its nozzle:

<!-- generated: parents -->

| Nozzle | Stock print preset the styles build on |
|---|---|
| 0.2 | `0.10mm Standard @BBL H3C 0.2 nozzle` |
| 0.4 | `0.20mm Standard @BBL H3C` |
| 0.6 | `0.30mm Standard @BBL H3C 0.6 nozzle` |
| 0.8 | `0.40mm Standard @BBL H3C 0.8 nozzle` |

<!-- end generated -->

<!-- generated: styles -->

| Style or variant | Nozzle | Changed keys |
|---|---|---|
| Strong | 0.2 | `wall_loops` 5, `sparse_infill_density` 40%, `sparse_infill_pattern` gyroid, `top_shell_thickness` 1.0, `bottom_shell_thickness` 0.8 |
| Strong | 0.4 | `wall_loops` 5, `sparse_infill_density` 40%, `sparse_infill_pattern` gyroid, `top_shell_thickness` 1.4, `bottom_shell_thickness` 1.2 |
| Strong | 0.6 | `wall_loops` 4, `sparse_infill_density` 40%, `sparse_infill_pattern` gyroid, `top_shell_thickness` 1.6, `bottom_shell_thickness` 1.2 |
| Strong | 0.8 | `wall_loops` 3, `sparse_infill_density` 40%, `sparse_infill_pattern` gyroid, `top_shell_thickness` 1.8, `bottom_shell_thickness` 1.4 |
| MM-Support | all | `enable_support` 1, `support_type` normal(auto), `support_top_z_distance` 0, `support_bottom_z_distance` 0, `support_interface_top_layers` 3, `support_interface_bottom_layers` 3, `support_interface_spacing` 0, `support_interface_pattern` rectilinear_interlaced, `support_interface_filament` 2, `support_base_pattern` rectilinear-grid, `support_object_xy_distance` 0.3, `independent_support_layer_height` 0 |

<!-- end generated -->

Names read `<layer>mm <style> @H3C <nozzle>`, for example `0.20mm Strong MM-Support @H3C 0.4`. `Strong MM-Support` applies both styles. Each value is written once per hotend slot of the stock preset (Standard, High Flow and TPU 2.85 mm), so every hotend gets it.

The stock values below are from the stock profiles of the Bambu Studio release in the [README](https://github.com/filamend/filamend/blob/main/README.md); `uv run python src/resolve.py BBL "<preset>" <setting>` prints any of them. What a setting does is from Bambu Studio's source at that release: [`PrintConfig.cpp`](https://github.com/bambulab/BambuStudio/blob/v02.09.01.70/src/libslic3r/PrintConfig.cpp) and [`SupportParameters.hpp`](https://github.com/bambulab/BambuStudio/blob/v02.09.01.70/src/libslic3r/Support/SupportParameters.hpp).

### Strong

Strong is for parts that carry load. Values are per nozzle, 0.2 / 0.4 / 0.6 / 0.8:

| Setting | Bambu stock | Strong |
|---|---|---|
| `wall_loops` | 4 / 2 / 2 / 2 | 5 / 5 / 4 / 3 |
| `sparse_infill_density` | 15% | 40% |
| `sparse_infill_pattern` | grid | gyroid |
| `top_shell_thickness` (mm) | 0.8 / 1.0 / 0.8 / 0.8 | 1.0 / 1.4 / 1.6 / 1.8 |
| `bottom_shell_thickness` (mm) | 0 | 0.8 / 1.2 / 1.2 / 1.4 |

Bambu Studio adds top and bottom layers until a shell reaches its thickness. With the 0.4 nozzle at 0.2 mm layers, that gives 7 top layers instead of 5 and 6 bottom layers instead of 3. Expect longer prints and more filament than with the stock preset. The reason recorded for the style is load-bearing parts; no reason is recorded for the individual numbers.

### MM-Support

MM-Support prints supports whose interface, the layers that touch the part, comes from a second filament that doesn't bond to the part. Examples are a PLA interface under a PETG part, or HIPS under ASA. The interface touches the part with no gap, so the underside prints onto a solid surface, and the support still comes off because the two materials don't stick to each other.

Choose it when a supported surface matters and you can load a second filament that doesn't bond to the part's material. With only one filament, use the stock preset or Strong: at zero gap, support in the part's own material fuses to the part.

The values are the same for every nozzle, except the stock Z distances, which are 0.1 mm on the 0.2 nozzle and 0.2 mm on the others.

| Setting | Bambu stock | MM-Support | What it does | Reason |
|---|---|---|---|---|
| `enable_support` | 0 | 1 | Generates supports | Supports are what the style is for |
| `support_type` | tree(auto) | normal(auto) | Normal supports instead of tree supports, placed automatically | Reason not recorded |
| `support_interface_filament` | 0 (the part's filament) | 2 | Prints the interface with filament 2 of the project | An interface that doesn't bond to the part |
| `support_top_z_distance` | 0.1 or 0.2 | 0 | No gap between the interface and the part above it | The CC3D HIPS notes call for a breakaway interface at 0 mm gap |
| `support_bottom_z_distance` | 0.1 or 0.2 | 0 | No gap where support stands on the part | As above |
| `support_interface_spacing` | 0.5 | 0 | Solid interface layers | Reason not recorded |
| `support_interface_top_layers` | 2 | 3 | Interface layers under the part | Reason not recorded |
| `support_interface_bottom_layers` | 2 | 3 | Interface layers where support stands on the part | Reason not recorded |
| `support_interface_pattern` | auto | rectilinear_interlaced | Same lines as auto: Bambu Studio prints both as rectilinear | Reason not recorded |
| `support_base_pattern` | default | rectilinear-grid | Grid base; default gives normal supports a rectilinear base | Reason not recorded |
| `support_object_xy_distance` (mm) | 0.35 | 0.3 | Support sits 0.05 mm closer to the part's sides | Reason not recorded |
| `independent_support_layer_height` | not set (Bambu Studio default 1) | 0 | Support layers keep the part's layer heights. Bambu Studio also forces this while the prime tower is on | Reason not recorded |

MM-Support leaves these at stock:

- The support base: `support_filament` stays 0, so the base prints in the part's filament and only the interface uses filament 2.
- The prime tower: on, 60 mm wide. Bambu Studio prints it only when the plate uses more than one filament.
- Flushing volumes: no preset sets them. The values in Bambu Studio's flushing volumes dialog for the project apply.

To use it in Bambu Studio:

1. Choose the `Bambu Lab H3C <size> nozzle` printer and a `MM-Support` or `Strong MM-Support` print preset.
2. Make the interface material filament 2 in the project's filament list, and give the part a different filament.
3. Slice and check the preview: the interface in filament 2, the prime tower, and the estimated time and filament.
4. When you send the job, map filament 2 to the spool that holds it.

The preset can't check that the project has a second filament. With only one, Bambu Studio sets the interface filament to filament 1, because filament 2 doesn't exist ([`PrintObject.cpp` line 3637](https://github.com/bambulab/BambuStudio/blob/v02.09.01.70/src/libslic3r/PrintObject.cpp#L3637); from the source, unverified on a slice). The solid, zero-gap interface then prints in the part's own material and fuses to the part. The preview in step 3 shows which filament the interface uses.

Every layer that has interface needs at least one filament change. Each change adds time, and the purge and the prime tower use filament, so a part with interface on many layers takes longer and wastes more filament than with the stock preset. The slice preview shows both.

The preset doesn't check that the two materials separate. Try a new pair on a small part first. For HIPS under ASA, the CC3D HIPS notes advise dropping the HIPS temperature toward 245 C if it fuses to the ASA.

## Filament presets

Third-party filaments without an H3C stock preset. Each preset inherits the H3C Generic preset of its material for the nozzle; where the stock tree has a separate Generic preset for a nozzle, the filament gets a separate preset for it.

<!-- generated: filaments -->

| Preset | Material | Stock parent | Nozzles |
|---|---|---|---|
| SUNLU PLA+ 2.0 HQ 0.2 nozzle | PLA | `Generic PLA @BBL H3C 0.2 nozzle` | 0.2 |
| SUNLU PLA+ 2.0 HQ | PLA | `Generic PLA @BBL H3C` | 0.4, 0.6, 0.8 |
| SUNLU PLA Matte HQ 0.2 nozzle | PLA | `Generic PLA @BBL H3C 0.2 nozzle` | 0.2 |
| SUNLU PLA Matte HQ | PLA | `Generic PLA @BBL H3C` | 0.4, 0.6, 0.8 |
| SUNLU PETG 2.0 HQ 0.2 nozzle | PETG | `Generic PETG @BBL H3C 0.2 nozzle` | 0.2 |
| SUNLU PETG 2.0 HQ | PETG | `Generic PETG @BBL H3C` | 0.4, 0.6, 0.8 |
| eSUN PETG HQ 0.2 nozzle | PETG | `Generic PETG @BBL H3C 0.2 nozzle` | 0.2 |
| eSUN PETG HQ | PETG | `Generic PETG @BBL H3C` | 0.4, 0.6, 0.8 |
| SUNLU HS Matte PETG HQ 0.2 nozzle | PETG HF | `Generic PETG HF @BBL H3C 0.2 nozzle` | 0.2 |
| SUNLU HS Matte PETG HQ | PETG HF | `Generic PETG HF @BBL H3C 0.4 nozzle` | 0.4, 0.6, 0.8 |
| CC3D HIPS HQ 0.2 nozzle | HIPS | `Generic HIPS @BBL H3C 0.2 nozzle` | 0.2 |
| CC3D HIPS HQ | HIPS | `Generic HIPS @BBL H3C 0.4 nozzle` | 0.4, 0.6, 0.8 |
| Anycubic ASA HQ 0.2 nozzle | ASA | `Generic ASA @BBL H3C 0.2 nozzle` | 0.2 |
| Anycubic ASA HQ | ASA | `Generic ASA @BBL H3C 0.4 nozzle` | 0.4, 0.6, 0.8 |
| SUNLU ASA HQ 0.2 nozzle | ASA | `Generic ASA @BBL H3C 0.2 nozzle` | 0.2 |
| SUNLU ASA HQ | ASA | `Generic ASA @BBL H3C 0.4 nozzle` | 0.4, 0.6, 0.8 |
| SUNLU TPU 95A HQ | TPU | `Generic TPU @BBL H3C` | 0.4 |

<!-- end generated -->

Each preset sets the maker's nozzle temperatures and range, the density where a source gives it, and the maker as `filament_vendor`. Compared with the Generic parents, which hold the same values on every nozzle for these settings (a dash keeps the Generic value):

| Filament | Generic parent | Nozzle C | First layer C | Range C | Density g/cm³ |
|---|---|---|---|---|---|
| SUNLU PLA+ 2.0 HQ | PLA | 220 → 215 | - | 190-240 → 205-245 | 1.24 → 1.21 |
| SUNLU PLA Matte HQ | PLA | 220 → 215 | - | 190-240 → 205-245 | 1.24 → 1.31 |
| SUNLU PETG 2.0 HQ | PETG | 255 → 240 | 255 → 245 | 220-270 → 230-270 | 1.27 → 1.22 |
| eSUN PETG HQ | PETG | 255 → 245 | 255 → 245 | 220-270 → 230-260 | - |
| SUNLU HS Matte PETG HQ | PETG HF | 220 → 245 | 220 → 250 | 220-270 → 240-260 | - |
| CC3D HIPS HQ | HIPS | 240 → 250 | 240 → 250 | 220-270 → 240-260 | 1.06 → 1.04 |
| Anycubic ASA HQ | ASA | 260 → 265 | 260 → 265 | 240-280 → 260-280 | 1.04 → 1.09 |
| SUNLU ASA HQ | ASA | - | - | 240-280 → 250-280 | - |
| SUNLU TPU 95A HQ | TPU | 230 → 220 | 230 → 225 | 200-250 → 190-230 | 1.24 → 1.21 |

The temperatures and ranges come from the maker's data sheet named in each preset's notes, and the densities from that data sheet or the filament database named there. Where a maker ties its temperatures to print speeds, [Temperature and print speed](#temperature-and-print-speed) gives the reason for the value; for the other filaments, no reason is recorded for where each temperature sits inside the maker's range. No reason is recorded for the first layer running 5 C hotter on some filaments. Every other value, the chamber target included, comes from the H3C Generic parent, unless a data sheet or a filament database (named in the preset's notes) gives a number. ASA heats the chamber to the stock 60 C; HIPS keeps the stock chamber off. A job heats the chamber to the highest target among its filaments, so an ASA part with HIPS support prints at 60 C. The Notes tab carries the maker's data sheet values and drying advice.

### Temperature and print speed

Some makers give one temperature band for slow printing and a hotter one for fast printing. The presets keep the stock print speeds, so the band that applies depends on how fast the stock presets actually print.

The filament's flow limit (`filament_max_volumetric_speed`) caps the speed: Bambu Studio slows any line whose flow would pass it. The fastest a line can print is the flow limit divided by the line's cross-section, which Bambu Studio takes as `h × (w − 0.215 h)` for layer height `h` and line width `w` ([`Flow.cpp`](https://github.com/bambulab/BambuStudio/blob/v02.09.01.70/src/libslic3r/Flow.cpp#L235-L241)). With the stock presets:

| Nozzle | Stock print preset: layer, line width | Stock flow limit (mm³/s) | Fastest line (mm/s) |
|---|---|---|---|
| 0.2 | 0.10 mm, 0.22 mm | PLA 1.6, PETG 1, ASA 2 | PLA 81, PETG 50, ASA 101 |
| 0.4 | 0.20 mm, 0.42-0.45 mm | 12 | 147-159 |
| 0.6 | 0.30 mm, 0.62 mm | 12 | 72 |
| 0.8 | 0.40 mm, 0.82 mm | 12 | 41 |

So the 0.4 nozzle prints in the makers' fast band, the 0.2 and 0.6 nozzles in the slow band, and the 0.8 nozzle below the slowest band the makers name, where the slow band is the closest guidance. One filament preset serves the 0.4, 0.6 and 0.8 nozzles, so it needs a temperature that fits both bands. The maker's bands meet at one value, and each preset already uses it:

| Filament | Maker's bands | Nozzle C | First layer C | Decision |
|---|---|---|---|---|
| SUNLU PLA+ 2.0 HQ | 205-215 C at 50-100 mm/s, 215-245 C at 100-200 mm/s ([SUNLU](https://www.sunlu.com/products/pla-plus-2.0-3d-printing-filament)) | 215 | 220 | No change |
| SUNLU PLA Matte HQ | 205-215 C at 50-100 mm/s, 215-245 C at 100-230 mm/s ([SUNLU](https://www.sunlu.com/products/pla-matte-filament)) | 215 | 220 | No change |
| SUNLU PETG 2.0 HQ | 230-240 C at 50-100 mm/s, 240-270 C at 100-200 mm/s ([SUNLU](https://www.sunlu.com/products/petg-2.0)) | 240 | 245 | No change |
| SUNLU ASA HQ | 250-260 C at 50-100 mm/s, 260-280 C at 100-200 mm/s ([SUNLU](https://www.sunlu.com/products/asa-uv-resistant-filament)) | 260 | 260 | No change |

- A hotter temperature would suit the 0.4 nozzle's fast band, but would put the 0.6 and 0.8 nozzles above the slow band.
- A lower flow limit could keep the 0.4 nozzle under 100 mm/s (about 7.5 mm³/s), but the same limit would slow the 0.6 nozzle to about 45 mm/s and the 0.8 nozzle to about 26 mm/s.
- The flow limits stay at stock.
- The first layer prints its walls at 50 mm/s, in the slow band, and its infill on the 0.4 nozzle at 105 mm/s, in the fast band. On PLA and PETG its temperature is 5 C above the slow band and inside the fast band. The makers give no first-layer temperature, so it stays.

Two questions are for a test print to decide: whether the 0.4 nozzle, at the cool end of the fast band, prints better hotter inside that band, and whether the first layer on PLA and PETG prints better at the slow band's top value.

## Limits

- The presets match the Bambu Studio version in the [README](https://github.com/filamend/filamend/blob/main/README.md). Other versions may report a missing parent preset (unverified).
- Temperatures and drying advice come from the makers' data sheets and are starting points for your own spool.
