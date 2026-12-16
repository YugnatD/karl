# Karl

Karl is a 3.3-million-parameter language model that runs entirely on a Digilent Basys 3, a small FPGA board with no external RAM. You plug in a serial terminal, type plain English, and Karl answers. It tells short stories, and it controls the board: LEDs, VGA shapes, the 7-segment display, switches and timers.

```
Karl
> turn on LD0
Ok, LD0 is shining!

> which switches are on?
SW0 and SW1 are up.

> every second increment the led bus
Ok, the LEDs count up every second.

> tell me a story about a cat
Once upon a time, in a small house, there was a little boy named Tim. Tim was a lucky boy because he had a big, harmless cat. [...]
```

The tokenizer, the network, the sampling and the actions are all custom VHDL. There is no soft processor, and the PC is only a terminal. The bitstream is built with open-source tools (Yosys, GHDL, nextpnr), without Vivado.

![Shapes drawn by Karl, captured from the VGA output](docs/vga_shapes.png)

| | |
|---|---|
| Model | 3,276,800 parameters, int4 weights, 512-token vocabulary |
| Speed | 13.4 tokens/s, about 1.5 s for a command and 20 s for a story |
| Context | 128 tokens, roughly 330 characters |
| Start-up | 5.7 s from flash, no PC needed |
| Training | about 2 h 45 min on one RTX 3060 |

## Try it

You need a Basys 3, `openFPGALoader`, and a serial terminal. Ready-to-use files are in [`prebuilt/`](prebuilt/).

**This overwrites the demo that ships in the board's flash.** Save it first if you want to keep it:

```bash
openFPGALoader -b basys3 --dump-flash --file-size 4194304 original_flash.bin
```

Then write the bitstream and the weights, and restart the FPGA:

```bash
openFPGALoader -b basys3 --enable-quad        # the weights are read in quad mode
openFPGALoader -b basys3 -f --verify prebuilt/karl_top.bit
openFPGALoader -b basys3 -f -o 0x220000 --file-type raw --verify prebuilt/karl.bin
openFPGALoader -b basys3 --reset
picocom -b 115200 /dev/serial/by-id/*Digilent*if01*
```

Press Enter to get the prompt. Backspace works, and Ctrl-C cuts an answer short. The boot-mode jumper must be set to QSPI. This has been tested on one board, whose flash is a Macronix MX25L3233F; other Basys 3 revisions may carry a different chip.

### What you can ask

| Topic | Examples |
|---|---|
| LEDs | `turn on led 3 and led 12`, `toggle LD7`, `turn all the leds off` |
| VGA | `draw a red heart`, `show a yellow star on the screen`, `clear the screen` |
| 7-segment | `display the number 1234`, `clear the number` |
| Switches | `is switch 3 up?`, `how many switches are up?` |
| Timers | `blink led 4 every 2 seconds`, `count down on the leds every 3 seconds`, `stop` |
| Talk | `who are you?`, `hello`, `tell me a story about a dog` |

Shapes are star, circle, square, triangle and heart, in red, green, blue, yellow, cyan, magenta or white.

## How it works

![Hardware architecture](docs/architecture.svg)

When you type `turn on LD0` and press Enter:

1. **The terminal turns the text into tokens.** It looks for the longest matching vocabulary entry, testing one of the 512 entries per clock cycle, so a token takes about 5 µs.
2. **The prompt goes through the network, one token at a time.** For each token the core reads the six layers from flash in order and uses each weight as it arrives. Only activations and the attention cache live in on-chip memory.
3. **The core picks the next token.** It scores all 512 candidates and keeps the best. Commands are deterministic. For free text, such as stories, random noise is added to the scores (Gumbel-max sampling, temperature 0.7).
4. **The agent feeds that token back in,** and repeats until the model produces `<end>`.
5. **Each generated token is executed or printed.** Here Karl produces `<LED_ON><n0>Ok, LD0 is shining!<end>`. The two action tokens drive the LED directly and the rest is printed. No text is parsed to find commands.

Reading switches works the other way round. Karl produces `<SW_READ>`, the board inserts the switches that are up, for example `<n0><n1><SW_END>`, and Karl continues with that information in its context.

Timers run in hardware. `<EVERY><n1><LED_INC>` makes the board replay the action every second, even while Karl is answering something else.

### Why the flash sets the speed

Every generated token needs every weight once, and the weights (1.74 MB) only fit in the flash. At 25 MB/s, one pass takes about 70 ms, which caps the speed near 14 tokens/s. More multipliers would not help, so the design uses just 11 DSP blocks.

| Resource | Used | Available | |
|---|---|---|---|
| LUT | 9,969 | 20,800 | 48% |
| Flip-flops | 7,329 | 41,600 | 18% |
| Block RAM (36 Kb) | 29 | 50 | 58% |
| DSP48 | 11 | 90 | 12% |
| Flash | 3.95 MB | 4.19 MB | 94% |
| Clock | 108.0 MHz | 100 MHz needed | |

The attention cache takes 24 of the 29 block RAMs.

## The model

![Model structure](docs/model.svg)

Karl is a small Llama-style decoder, simplified where that saves hardware: RMSNorm has no learned gain, the activation is ReLU² (a multiplication), and rotary position angles are 16-bit integers that wrap around naturally.

| Block | Parameters |
|---|---|
| Embedding, shared with the output layer (512 × 256) | 131,072 |
| Attention, per layer (Q, K, V, O) | 163,840 |
| Feed-forward, per layer (256 → 704 → 256) | 360,448 |
| Six layers | 3,145,728 |
| **Total** | **3,276,800** |

All four attention heads share one key/value head. We compared it with two KV heads on shorter 1-billion-token runs: validation loss was 1.072 with one and 1.064 with two. One head halves the cache, so we kept it.

The attention cache is circular. Karl can write up to 400 tokens, but each one only attends to the last 128.

### Vocabulary

The vocabulary has 512 entries, so the embedding table is only 4% of the model. With 8,192 entries, it would need 2.1 million parameters on its own.

| Entries | Count | Examples |
|---|---|---|
| Special tokens | 48 | `<LED_ON>`, `<n5>`, `<EVERY>` |
| Single characters | 96 | printable ASCII and newline |
| Learned pieces, 2 to 8 characters | 368 | `" Lily"`, `" because"`, `" LED"`, `" screen"` |

The pieces come from a BPE run on a mix of about 80% stories and 20% commands. The candidates were then pruned to those that save the most characters under the greedy matching used by the hardware. On story text, the result averages 2.6 characters per token.

### Special tokens

| Token | Meaning |
|---|---|
| `<end>` `<user>` `<karl>` | end of text, start of the request, start of the answer |
| `<n0>` … `<n15>` | LED or switch number; `<n0>` to `<n9>` are also digits |
| `<LED_ON>` `<LED_OFF>` `<LED_TOGGLE>` `<ALL>` | act on the LEDs that follow, or on all of them |
| `<LED_INC>` `<LED_DEC>` | add or subtract 1 on the 16 LEDs, read as a binary number |
| `<VGA_SHOW>` `<VGA_CLEAR>` | draw a shape or clear the screen |
| `<star>` `<circle>` `<square>` `<triangle>` `<heart>` | shape |
| `<red>` `<green>` `<blue>` `<yellow>` `<cyan>` `<magenta>` `<white>` | colour |
| `<SEG>` `<SEG_OFF>` | show digits on the 7-segment display, or turn it off |
| `<SW_READ>` `<SW_END>` | ask for the switches; end of the list inserted by the board |
| `<EVERY>` `<STOP>` | repeat the next action every N seconds; stop the timer |

Three more are reserved. A full exchange looks like this:

```
<end><user>blink led 4 every 2 seconds<karl><EVERY><n2><LED_TOGGLE><n4>Ok, LD4 blinks every 2 seconds.<end>
```

## Training

**Data.** The stories are [TinyStories V2](https://huggingface.co/datasets/roneneldan/TinyStories), 853 million tokens once encoded; 30% of them are preceded by a request such as "tell me a story about a cat". The commands are synthetic: [`karl/commands.py`](karl/commands.py) combines phrasings, politeness, typos and expected actions into a 55-million-token corpus.

**Two stages, on one RTX 3060 (12 GB):**

| Stage | Tokens | Share of commands | Time |
|---|---|---|---|
| Floating point, from scratch | 4.0 billion (61,035 steps) | 15% | about 2 h 15 min |
| Quantization-aware fine-tuning | 0.8 billion (12,207 steps) | 20% | 29 min |

Each step uses 256 sequences of 256 tokens, with AdamW and a cosine learning rate. The timer commands were only added for the second stage.

**What happens to the loss.** This is the validation loss on stories, where lower is better:

| Point in training | Loss |
|---|---|
| Floating point, step 1,000 | 1.414 |
| Floating point, step 13,000 | 1.131 |
| Floating point, final | 1.014 |
| Same weights, quantized without fine-tuning | 1.141 |
| After quantization-aware fine-tuning | 1.071 |

Fine-tuning simulates the rounding of the hardware during training, so the model learns to work with it. It recovers a little over half of what quantization costs.

**Results.** These scores are for the integer model, the one the board runs. The requests use phrasings kept out of the training data; an action counts only if every token is right.

| Test | Exact |
|---|---|
| LED, VGA and 7-segment actions | 99.8% |
| Timer actions | 97.3% |
| No action when none is needed | 99.6% |
| Full answer after reading the switches | 96.3% |

The test draws 1,000 requests, plus 300 for the switch answers. They come from the same generator as the training data, so expect lower scores on wording it never anticipated.

### Quantization

| Value | Format |
|---|---|
| Weights | int4, in groups of 32 with one int8 scale |
| Residual stream | int16 |
| Normalised activations | int12 |
| Queries, keys, values | int8 |
| Feed-forward activations | uint8 |

The normalised activations need 12 bits because one dimension reaches about 15 times the typical amplitude. Clipping it to int8 raised the loss from 1.15 to 3.16.

## How we know the hardware is right

[`karl/quant.py`](karl/quant.py) contains `IntKarl`, an integer-only model in which every operation matches the RTL. It is the reference for everything else:

- **Core, in simulation:** all 128,772 intermediate values over 6 tokens are identical, and so are all 160 chosen tokens of a longer run that wraps the attention cache.
- **Core, on the board:** 400 out of 400 next-token choices are identical.
- **Tokenizer, in simulation:** 153 lines, 2,193 tokens, identical to the Python version.
- **Start-up, on the board:** 8 out of 8 restarts from flash succeeded.

## Limits

- Stories are grammatical, but their logic drifts and they sometimes ignore the requested subject.
- Karl forgets everything between two requests, so `turn it off` has nothing to refer to.
- It speaks English only and drops accented letters. A line holds at most 255 characters.
- It still makes mistakes. Asked `is SW1 down?` with the switch up, it has answered "Yes, SW1 is up."
- Timing depends on the place-and-route seed: of the 11 we tried on the final design, two reached 100 MHz (101.8 and 108.0 MHz). After any change to the RTL, try several seeds.

## Build it yourself

Everything was developed on Linux x86-64 with Python 3.10. Code comments are in French.

<details>
<summary><b>Train the model</b> (NVIDIA GPU, about 10 GB of disk)</summary>

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
mkdir -p data && cd data
for s in train valid; do wget https://huggingface.co/datasets/roneneldan/TinyStories/resolve/main/TinyStoriesV2-GPT4-$s.txt; done
cd ..
.venv/bin/python karl/encode_corpus.py
.venv/bin/python karl/train.py --name karl1_float --gtok 4
.venv/bin/python karl/train.py --name karl1_q --qat runs/karl1_float/ckpt.pt --gtok 0.8 --lr 3e-4 --cmd-frac 0.2
mkdir -p rtl/build && .venv/bin/python karl/export.py runs/karl1_q/ckpt.pt    # writes rtl/build/karl.bin
```

`karl/vocab.json` is included. Running `karl/build_vocab.py` again produces a different vocabulary, and the model must then be retrained.

Our first stage was interrupted at step 13,000 to fix a flaw in the command corpus, and the timer phrases were added before the second stage. A run from scratch will therefore not give exactly the same weights.

</details>

<details>
<summary><b>Build the bitstream</b> (about 5 minutes)</summary>

The scripts expect two toolchains in `tools/`:

- `tools/oss-cad-suite`: [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build/releases), release 2026-12-14 (Yosys, GHDL, Verilator, openFPGALoader).
- `tools/openxc7`: nextpnr and `fpga-as` from the [openXC7 toolchain installer](https://github.com/openXC7/toolchain-installer), built with `INSTALL_PREFIX=$PWD/tools/openxc7`. We used nextpnr commit `12b4fb47`.

```bash
XDC=$PWD/rtl/top/karl_top.xdc PNR_ARGS="--seed 3" rtl/build.sh karl_top $(cat rtl/core_files.txt rtl/top_files.txt) rtl/top/karl_top.vhd
.venv/bin/python rtl/crit.py karl_top      # critical path, with VHDL names
```

The result is `rtl/build/karl_top.bit`. DSP blocks are instantiated by hand because Yosys inference gave us a wrong netlist on one design.

</details>

<details>
<summary><b>Run the tests</b></summary>

```bash
# Tokenizer and terminal against the Python tokenizer
.venv/bin/python rtl/sim/gen_terminal.py
rtl/sim.sh tb_terminal rtl/lib/ram_sdp.vhd rtl/lib/terminal.vhd rtl/sim/tb_terminal.vhd

# Inference core against the integer model: 2 tokens, every intermediate value
# (needs a checkpoint, the encoded data and a GPU)
rtl/sim/core/build.sh
.venv/bin/python rtl/sim/core/check.py runs/karl1_q/ckpt.pt 2 2

# On the board: compares with the weights in rtl/build/karl.bin (needs the encoded data and a GPU)
.venv/bin/python karl/board_check.py 300
.venv/bin/python karl/board_test.py
```

The board tests use a binary protocol, entered with bytes `FF B1` and left with `FE`. Close your serial terminal before running them.

</details>

### Repository layout

| Path | Contents |
|---|---|
| `karl/` | tokenizer, corpus, model, training, quantization, export, board scripts |
| `rtl/lib/` | VHDL modules; `karl_core.vhd` is the inference core |
| `rtl/top/` | top level and pin constraints |
| `rtl/sim/` | testbenches |
| `rtl/bringup/`, `flashtest/`, `mvtest/`, `coretest/` | earlier designs used to bring up the board step by step |
| `prebuilt/` | bitstream and weights, ready to flash |
| `runs/` | training logs |
| `docs/` | figures, and the script that draws the diagrams |

## Credits

The stories come from the [TinyStories](https://arxiv.org/abs/2305.07759) dataset by Ronen Eldan and Yuanzhi Li. The hardware flow relies on [Yosys](https://github.com/YosysHQ/yosys), [GHDL](https://github.com/ghdl/ghdl), [openXC7](https://github.com/openXC7) and [openFPGALoader](https://github.com/trabucayre/openFPGALoader). Karl was designed and written with [Claude Code](https://claude.com/claude-code).

## License

[MIT](LICENSE). The TinyStories dataset is not included and has its own license.
