## PeriScope: An Effective Probing and Fuzzing Framework for the Hardware-OS Boundary

### Setup

#### Prerequisites

- An AArch64 toolchain
- `SSH` root access configured
- Python and dependent packages: `invoke` and `prettytable`
- Go and Syzkaller packages


#### Building and flashing boot image

- Get kernel source code and apply the [patches](linux) (follow the `README` located in `periscope-npu` directory)
- Make sure to have the following config options set

    ```
    CONFIG_KCOV=y
    CONFIG_HWIOTRACE=y
    CONFIG_HWIOFUZZ=y
    CONFIG_KHWIO_MMIO=y
    CONFIG_KHWIO_STREAMING_DMA=y
    CONFIG_KHWIO_CONSISTENT_DMA=y
    ```

- Build the kernel and create a boot image, and flash it


#### Building executor and fuzzer (AFL)

```bash
make executor fuzzer

# Push executables to the target device
python host/cli.py push --executables
```


### Monitoring and seed generation

```bash
# enable tracing
python host/cli.py monitor --enable
python host/cli.py monitor --status # should return "enabled"

# enable probes
python host/cli.py monitor --list-probes
python host/cli.py monitor --activate <CTX_ID>
```

```bash
# enable monitoring for active probes for the specified duration
python host/cli.py monitor --trace <MONITOR_SEC>

# check trace_pipe in $PWD
```

```bash
python host/cli.py monitor --parse trace_pipe --generate-seed <SEED_DIR>
python host/cli.py push --seed <SEED_DIR>
```

### Starting automated fuzzing

```bash
# create CONFIG_FILE for your needs (see orangepi.cfg)
python host/manager.py --config <CONFIG_FILE>
```
