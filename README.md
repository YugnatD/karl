# Karl

Karl is a 3.3-million-parameter language model that runs entirely on a Digilent Basys 3, a small FPGA board with no external RAM. You plug in a serial terminal and type plain English. Karl answers by **writing a small program**, which a custom coprocessor on the same chip then runs: it drives the LEDs, the 7-segment display and a VGA framebuffer, and reads the switches and buttons.

```
Karl
> blink led 4 every second
LD4 blinks every second.
> show 12 * 12 on the display
The result is on the display.
> is switch 3 up?
No, SW3 is down.
> when the button is pressed toggle led 3
Ok, I watch the center button.
> draw a house with a tree
I drew a house and a tree.
```

Behind the first answer, Karl wrote `LOOP TOG LED 4 WAIT 1`. The program keeps running while you talk about something else, next to up to three others.

The tokenizer, the network, the sampling, the coprocessor and the GPU are all custom VHDL. There is no soft processor, and the PC is only a terminal. The bitstream is built with open-source tools (Yosys, GHDL, nextpnr), without Vivado.

![Eight pictures drawn by Karl, captured from the board's VGA output](docs/vga.png)

*Captured from the VGA output. The requests were: a house with a tree, a smiley face, a red heart, the french flag, a boat and a moon, a robot, a rocket, a yellow star and a blue circle.*

| | |
|---|---|
| Model | 3,276,800 parameters, int4 weights, 512-token vocabulary |
| Speed | 13.4 tokens/s, about 2 s for a simple command |
| Context | 128 tokens, kept from one request to the next |
| Accuracy | 77 of 80 free-form requests understood ([details](#results)) |
| Start-up | under 6 s from flash, no PC needed |
| Training | about 2 h 40 min on one RTX 3060 |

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

Press Enter to get the prompt. Backspace works, and Ctrl-C cuts an answer short. Pressing Enter on an empty line makes Karl forget the conversation; running programs continue. The boot-mode jumper must be set to QSPI. The bitstream and the weights go together, so always update both. This has been tested on one board, whose flash is a Macronix MX25L3233F; other Basys 3 revisions may carry a different chip.

### What you can ask

| Topic | Examples |
|---|---|
| LEDs | `turn on led 3 and led 12`, `blink led 4 every 2 seconds`, `make a led chaser` |
| 7-segment | `display the number 1234`, `start a counter on the 7 segment`, `count down from 10` |
| Drawing | `draw a red heart`, `draw a house with a tree`, `draw the french flag`, `bounce a blue circle` |
| Reacting | `if switch 4 and switch 5 are up turn on led 15`, `when the button is pressed toggle led 3` |
| Reading | `is switch 3 up?`, `which switches are up?`, `what is 12 * 7?`, `roll a dice` |
| Sequences | `turn on led 1 and 2 seconds later turn on led 2` |
| Stopping | `stop`, `turn off led 4` (also ends its blinking), `reset everything` |
| Talk | `who are you?`, `tell me a story about a dog` |

Karl can draw eight shapes (square, circle, triangle, star, heart, moon, diamond, and a triangle pointing down) in seven colours, and combines them into simple objects.

## How it works

![Hardware architecture](docs/architecture.svg)

When you type `turn on LD0` and press Enter:

1. **The terminal turns the text into tokens.** It looks for the longest matching vocabulary entry, testing one of the 512 entries per clock cycle, so a token takes about 5 µs.
2. **The prompt goes through the network, one token at a time.** For each token the core reads the six layers from flash in order and uses each weight as it arrives. Only activations and the attention cache live in on-chip memory.
3. **The core picks the next token.** It scores all 512 candidates and keeps the best. Commands are deterministic. For free text, such as stories, random noise is added to the scores (Gumbel-max sampling, temperature 0.7).
4. **The agent feeds that token back in,** and repeats until the model produces `<end>`.
5. **Program tokens go to the coprocessor, text tokens to the terminal.** Here Karl produces `<ON><LED><n0>LD0 is on.<end>`. The first text token closes the program, which starts at once. No text is parsed to find commands.

### The coprocessor

Each instruction or operand is one token of the model's vocabulary, so the program Karl writes is also the machine code. Nothing is compiled.

| Request | Program |
|---|---|
| `turn on LD0 and LD3` | `ON LED 0 3` |
| `blink led 4 every second` | `LOOP TOG LED 4 WAIT 1` |
| `show 12 * 12 on the display` | `SET SEG 12 MUL SEG 12` |
| `when the button is pressed toggle led 3` | `LOOP WHEN BTN 0 TOG LED 3` |
| `draw a red star` | `CLS DRAW 3 4 2 8 8 4` (shape, x, y, width, height, colour) |

There are four task slots of up to 64 tokens. Every millisecond, the coprocessor runs each task until its next wait. A new program ends the running loops that write to the same outputs, so `turn off led 4` also stops LD4 blinking. Programs that react to a switch or a button are kept. If all four slots are busy, the new program replaces one of them.

Reading works the other way round. Karl produces `<READ><SW><n3>`, the board inserts the value followed by `<GOT>`, and Karl continues with that information in its context:

```
<user>is switch 3 up?<karl><READ><SW><n3><n0><GOT>No, SW3 is down.<end>
```

The arithmetic is done by the coprocessor too. For `what is 12 * 7?`, Karl only has to write `SET A 12 MUL A 7 READ A`.

### The GPU

`DRAW` stretches a 64 × 64 shape to the requested size and paints it into a 320 × 240 framebuffer with 8 colours, shown at 640 × 480. Positions use a 16 × 12 grid, so a coordinate is always a single token. `CLS` waits for the vertical blanking, which keeps animations from flickering.

### Why the flash sets the speed

Every generated token needs every weight once, and the weights (1.74 MB) only fit in the flash. At 25 MB/s, one pass takes about 70 ms, which caps the speed near 14 tokens/s. More multipliers would not help, so the design uses just 11 DSP blocks.

| Resource | Used | Available | |
|---|---|---|---|
| LUT | 9,612 | 20,800 | 46% |
| Flip-flops | 5,912 | 41,600 | 14% |
| Block RAM (36 Kb) | 37.5 | 50 | 75% |
| DSP48 | 11 | 90 | 12% |
| Flash | 3.95 MB | 4.19 MB | 94% |
| Clock | 106.8 MHz | 100 MHz needed | |

The attention cache alone takes 24 block RAMs.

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

All four attention heads share one key/value head. For the first version, we compared it with two KV heads on shorter 1-billion-token runs: validation loss was 1.072 with one and 1.064 with two. One head halves the cache, so we kept it.

The attention cache is circular. Karl can write up to 400 tokens, but each one only attends to the last 128. Earlier requests stay in that window, so a follow-up can refer to them.

### Vocabulary

The vocabulary has 512 entries, so the embedding table is only 4% of the model. With 8,192 entries, it would need 2.1 million parameters on its own.

| Entries | Count | Examples |
|---|---|---|
| Special tokens | 64 | `<LOOP>`, `<LED>`, `<n5>`, `<READ>` |
| Single characters | 96 | printable ASCII and newline |
| Learned pieces, 2 to 8 characters | 352 | `" little"`, `" switch"`, `" color"`, `" button"` |

The pieces come from a BPE run on a mix of stories and commands. The candidates were then pruned to those that save the most characters under the greedy matching used by the hardware. No piece contains two consecutive digits, so numbers are always spelled digit by digit. The result averages 2.7 characters per token on commands and 2.1 on stories.

### Special tokens

| Token | Meaning |
|---|---|
| `<end>` `<user>` `<karl>` | end of text, start of the request, start of the answer |
| `<n0>` … `<n15>` | index, coordinate or colour; `<n0>` to `<n9>` are also decimal digits |
| `<LED>` `<LEDS>` `<SW>` `<SWS>` `<BTN>` `<SEG>` `<TIME>` `<RND>` | one LED or all 16, one switch or all 16, button, 7-segment number, uptime in seconds, random number |
| `<A>` `<B>` `<C>` `<D>` | variables, one set per task |
| `<ON>` `<OFF>` `<TOG>` | act on LEDs; `<OFF><SEG>` clears the display |
| `<SET>` `<ADD>` `<SUB>` `<MUL>` `<DIV>` `<ROL>` `<ROR>` | arithmetic and rotation, 16-bit signed |
| `<DRAW>` `<CLS>` | draw a shape, clear the screen |
| `<LOOP>` `<REP>` `<IF>` `<ELSE>` `<END>` `<EQ>` `<LT>` `<GT>` | control flow |
| `<WAIT>` `<TICK>` `<WHEN>` | wait for seconds, for tenths of a second, or until a condition becomes true |
| `<STOP>` | end the other tasks |
| `<READ>` `<GOT>` | ask the board for a value; end of the inserted value |

Seven more are reserved. [`karl/isa.py`](karl/isa.py) holds the full definition of the instruction set and the simulator that serves as its reference.

## Training

**Data.** The commands are synthetic. [`karl/commands.py`](karl/commands.py) combines phrasings, politeness, typos and the matching programs into about 1.35 billion tokens of conversations. They cover every instruction: sequences, loops, conditions, animations, drawings, arithmetic, reading and follow-up requests. Requests are also composed from smaller parts (a target, an action, a delay, a period, an event, a repeat count), so the model sees combinations rather than fixed sentences. The stories are [TinyStories V2](https://huggingface.co/datasets/roneneldan/TinyStories), about 1 billion tokens once encoded, and mostly serve to teach English.

**Two stages, on one RTX 3060 (12 GB):**

| Stage | Tokens | Share of commands | Time |
|---|---|---|---|
| Floating point, from scratch | 4.0 billion (61,035 steps) | 75% | 2 h 10 min |
| Quantization-aware fine-tuning | 0.8 billion (12,207 steps) | 75% | 30 min |

Each step uses 256 sequences of 256 tokens, with AdamW and a cosine learning rate. Fine-tuning simulates the rounding of the hardware during training, so the model learns to work with it. Because the board keeps the conversation in context, this stage also mixes stories and commands in the same sequence for 20% of the command rows.

**What happens to the loss.** Lower is better. Story loss is the one that keeps falling; commands level off early.

| Point in training | Stories | Commands |
|---|---|---|
| Floating point, step 1,000 | 1.429 | 0.722 |
| Floating point, step 13,000 | 1.086 | 0.646 |
| Floating point, final | 0.937 | 0.623 |
| Same weights, quantized without fine-tuning | 1.025 | |
| After quantization-aware fine-tuning | 0.978 | 0.631 |

The command loss cannot approach zero, since the corpus picks requests and answers at random.

### Results

These scores are for the integer model, the one the board runs. A program counts as right if it has the same effect as the expected one in the simulator, with switches and buttons changing at random.

| Test | Right |
|---|---|
| 1,000 requests from the generator, with phrasings kept out of training | 100% |
| 109 hand-written requests, used to improve the generator | 106 (97%) |
| The same 109, right after a story | 105 (96%) |
| **80 other hand-written requests, never used to correct anything** | **77 (96%)** |
| **611 more hand-written requests, never used to correct anything** | **584 (96%)** |

The last two lines are the best guess for real use, and still a little flattering: the generator happens to produce about a quarter of these sentences word for word. Expect roughly one request in twenty to be misunderstood when you phrase it your own way.

Version 2.1 changed only the training data, so the bitstream is the one from version 2. With the version 2 weights, the same four hand-written lines read 103, 103, 73 and 511.

### Number formats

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

- **Core, in simulation:** 42,828 intermediate values over 2 tokens are identical with the current weights. The core has not changed since the first version, where 160 tokens were also checked across a wrap of the attention cache.
- **Core, on the board:** 800 out of 800 next-token choices are identical, 400 on stories and 400 on commands.
- **Coprocessor, in simulation:** 157,475 steps identical to the Python simulator, including 4,018 deliberately damaged programs.
- **GPU, in simulation:** 10 images, 224 drawing commands, no pixel differs.
- **Tokenizer, in simulation:** 153 lines, 2,607 tokens, identical to the Python version.
- **Start-up, on the board:** 3 out of 3 restarts from flash succeeded.

## Limits

- It makes mistakes on unusual wording. `make LD9 bright` rotates the LEDs, and `i need light 10` turns LD10 off.
- It sometimes writes a program for a request it should decline.
- With four programs running, even a one-off command replaces one of them.
- Stories are grammatical, but their logic drifts and they sometimes ignore the requested subject.
- It speaks English only and drops accented letters. A line holds at most 255 characters.
- Timing depends on the place-and-route seed: 4 of the 12 we tried reached 100 MHz. After any change to the RTL, try several seeds.

## Build it yourself

Everything was developed on Linux x86-64 with Python 3.10. Code comments are in French.

<details>
<summary><b>Train the model</b> (NVIDIA GPU, about 10 GB of disk)</summary>

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
mkdir -p data && cd data
for s in train valid; do wget https://huggingface.co/datasets/roneneldan/TinyStories/resolve/main/TinyStoriesV2-GPT4-$s.txt; done
cd ..
.venv/bin/python karl/encode_corpus.py 850       # number of command chunks; writes data/v21/
.venv/bin/python karl/train.py --name karl21_float --gtok 4 --cmd-frac 0.75
.venv/bin/python karl/train.py --name karl21_q --qat runs/karl21_float/ckpt.pt --gtok 0.8 --lr 3e-4 --cmd-frac 0.75
.venv/bin/python karl/evalcmd.py runs/karl21_q/ckpt.pt final
mkdir -p rtl/build && .venv/bin/python karl/export.py runs/karl21_q/ckpt.pt    # writes rtl/build/karl.bin
```

`karl/vocab.json` is included. Running `karl/build_vocab.py` again produces a different vocabulary, and the model must then be retrained.

`karl/handtest.txt`, `karl/handtest2.txt` and `karl/handtest3.txt` are the hand-written test sets. Do not use the last two to correct the generator, or they stop measuring anything.

</details>

<details>
<summary><b>Build the bitstream</b> (several place-and-route runs)</summary>

The scripts expect two toolchains in `tools/`:

- `tools/oss-cad-suite`: [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build/releases), release 2026-12-14 (Yosys, GHDL, Verilator, openFPGALoader).
- `tools/openxc7`: nextpnr and `fpga-as` from the [openXC7 toolchain installer](https://github.com/openXC7/toolchain-installer), built with `INSTALL_PREFIX=$PWD/tools/openxc7`. We used nextpnr commit `12b4fb47`.

```bash
rtl/seeds.sh 1 12 5                        # synthesis, then seeds 1 to 12, five at a time
.venv/bin/python rtl/crit.py karl_top      # critical path, with VHDL names
```

The fastest seed that reaches 100 MHz is kept in `rtl/build/karl_top_v2.bit`. Ours is seed 7. `karl/gen_shapes.py` regenerates the GPU's shape table. DSP blocks are instantiated by hand because Yosys inference gave us a wrong netlist on one design.

</details>

<details>
<summary><b>Run the tests</b></summary>

```bash
# Tokenizer and terminal against the Python tokenizer
.venv/bin/python rtl/sim/gen_terminal.py
rtl/sim.sh tb_terminal rtl/lib/ram_sdp.vhd rtl/lib/terminal.vhd rtl/sim/tb_terminal.vhd

# Coprocessor and GPU against the Python simulator, then the agent
.venv/bin/python rtl/sim/gen_coproc.py
rtl/sim.sh tb_coproc rtl/lib/coproc.vhd rtl/sim/tb_coproc.vhd
.venv/bin/python rtl/sim/gen_gpu.py
rtl/sim.sh tb_gpu rtl/lib/shape_pkg.vhd rtl/lib/gpu.vhd rtl/sim/tb_gpu.vhd
rtl/sim.sh tb_agent rtl/lib/coproc.vhd rtl/lib/agent.vhd rtl/sim/tb_agent.vhd

# Inference core against the integer model: 2 tokens, every intermediate value
# (needs a checkpoint, the encoded data and a GPU)
rtl/sim/core/build.sh
.venv/bin/python rtl/sim/core/check.py runs/karl21_q/ckpt.pt 2 2

# On the board: LEDs, display and tasks, then a few requests in English
.venv/bin/python karl/board_test.py

# On the board: every token choice against the integer model
.venv/bin/python karl/board_check.py ref prebuilt/karl.bin   # reference, needs the encoded data
.venv/bin/python karl/board_check.py
```

The board tests use a binary protocol, entered with bytes `FF B1` and left with `FE`. Close your serial terminal before running them.

</details>

### Repository layout

| Path | Contents |
|---|---|
| `karl/` | tokenizer, corpus, instruction set and simulator, model, training, quantization, export, board scripts |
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
