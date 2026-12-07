# periscope-rk3588-npu
Porting PeriScope (hardware↔driver MMIO fuzzer) to Linux 5.10 ARM64 to fuzz the RK3588 NPU driver (rknpu) on Orange Pi 5 Plus


## Requirements

- Host: Ubuntu 22.04 LTS
- Orange Pi 5 Plus board (Rockchip RK3588)
- microSD card (≥ 32 GB) with Orange Pi Ubuntu Jammy (headless) flashed, kernel 5.10.160-rockchip-rk3588
- SSH access to the board (host and board on the same network); root SSH login must be enabled on the board, so the host can also run `ssh root@<board-ip>` and access the board as root.
- 5V/4A USB-C power supply (Orange Pi 5 Plus official spec)
- (recommended) USB-to-TTL serial (UART) adapter — serial console for boot logs and kernel panics

# Setup 

### First compilation

On PC host:

```bash
cd periscope-npu
```

```bash
sudo apt-get update
sudo apt-get install -y git
sudo apt install -y git wget curl rsync sudo bc bison flex build-essential gcc g++ make cmake patch unzip zip cpio file kmod libncurses-dev libssl-dev libelf-dev device-tree-compiler python3 python3-pip python3-setuptools qemu-user-static binfmt-support debootstrap parted dosfstools e2fsprogs lz4 lzop u-boot-tools
git clone https://github.com/orangepi-xunlong/orangepi-build.git -b next
```

The `orangepi-build` folder will contain:
-	`build.sh`: Compile the startup script
-	`external`: Contains the configuration files needed to compile the image, specific scripts, and the source code of some programs, etc.
- `LICENSE`: GPL 2 license file
- `README.md`: orangepi-build documentation
- `scripts`: General script for compiling linux images

1.	Run the `build.sh` script, remember to add sudo permission:
```bash
sudo ./build.sh
```
2.	Select Kernel package, then press Enter:

<img width="1004" height="203" alt="image" src="https://github.com/user-attachments/assets/30ef1e13-5b31-466a-a97d-be1a8c3df613" />

3.	Then select the model of the development board:

<img width="1004" height="504" alt="image" src="https://github.com/user-attachments/assets/9387fd86-06d1-4e9b-bcb6-1d07f48a678b" />

4.	Then it will prompt whether to display the kernel configuration interface. If you do not need to modify the kernel configuration, select the first one. If you need to modify the kernel configuration, select the second one:

<img width="1004" height="152" alt="image" src="https://github.com/user-attachments/assets/624aba34-01ff-46d3-87a4-ad13d8b562b3" />

5.	If you choose to display the kernel configuration menu (the second option) in step 4), the kernel configuration interface opened by `make menuconfig` will pop up. In this case choose the option `legacy (old stable/legacy)` and after modifying the kernel configuration, save and exit. After exiting, the kernel source code will be compiled.

After compilation is finished, the `.debs` files will be generated in `/path/orangepi-build/output/debs`:
- `linux-headers-legacy-rockchip-rk3588_1.2.2_arm64.deb`
- `linux-dtb-legacy-rockchip-rk3588_1.2.2_arm64.deb`
- `linux-image-legacy-rockchip-rk3588_1.2.2_arm64.deb`

Transfer them to the board and install them:

```bash
cd ~/periscope-npu/orangepi-build/output/debs
scp linux-image-legacy-rockchip-rk3588_1.2.2_arm64.deb \
    linux-dtb-legacy-rockchip-rk3588_1.2.2_arm64.deb \
    linux-headers-legacy-rockchip-rk3588_1.2.2_arm64.deb \
    root@<board-ip>:/home/orangepi/
```

```bash
ssh root@<board-ip>
dpkg -i /home/orangepi/linux-image-legacy-rockchip-rk3588_1.2.2_arm64.deb
dpkg -i /home/orangepi/linux-headers-legacy-rockchip-rk3588_1.2.2_arm64.deb
dpkg -i /home/orangepi/linux-dtb-legacy-rockchip-rk3588_1.2.2_arm64.deb
sync
```

Then restart the development board and then check whether the kernel-related modifications have taken effect.
```bash
reboot
```
> [!NOTE]
> If the reboot stops at `#obi` (bootloader u-boot), physically turn the board off and on or try re-typing `reboot` in the console.

### Kernel configuration and patching 

Apply the PeriScope patch from the **kernel tree root**:

```bash
cd ~/periscope-npu/orangepi-build/kernel/orange-pi-5.10-rk35xx
git apply --check  /path/to/periscope-rk3588-5.10-FULL.patch   # dry-run (should be silent)
git apply          /path/to/periscope-rk3588-5.10-FULL.patch   # apply
```

If the tree is not a git repo: 

```bash
cd ~/periscope-npu/orangepi-build/kernel/orange-pi-5.10-rk35xx
patch -p1 < /path/to/periscope-rk3588-5.10-FULL.patch
```

Enable CONFIG options:

```bash
cd ~/periscope-npu/orangepi-build/kernel/orange-pi-5.10-rk35xx
scripts/config --file ../../external/config/kernel/linux-rockchip-rk3588-legacy.config \
  --enable CONFIG_KCOV --enable CONFIG_DEBUG_INFO \
  --enable CONFIG_KASAN --enable CONFIG_KASAN_GENERIC --enable CONFIG_KASAN_OUTLINE \
  --enable CONFIG_DEBUG_KMEMLEAK \
  --enable CONFIG_HWIOTRACE --enable CONFIG_HWIOFUZZ \
  --enable CONFIG_KHWIO_MMIO --enable CONFIG_KHWIO_STREAMING_DMA --enable CONFIG_KHWIO_CONSISTENT_DMA
```

Re-run build:

```bash
cd ~/periscope-npu/orangepi-build
sudo ./build.sh IGNORE_UPDATES=yes BOARD=orangepi5plus BRANCH=legacy \
     BUILD_OPT=kernel KERNEL_CONFIGURE=no
```

Transfer the `.deb` files generated at the end of the kernel compilation to the board and install them as described in the previous section.

Access the board as root and run :

```bash
ssh root@<board-ip>
uname -a
cat /sys/kernel/debug/tracing/available_tracers   # must be shown 'hwiotrace'
```

### RKNN-Toolkit2 setup

These steps must be performed directly on the board (RK3588).

Access the board via SSH:

```bash
ssh orangepi@<board-ip>
```

1. System update and installation of Git and pip3:

```bash
sudo apt update
sudo apt install git python3-pip -y
```

2. Working directory creation and cloning of the official repository:

```bash
mkdir -p ~/tirocinio
cd ~/tirocinio
git clone --depth=1 https://github.com/airockchip/rknn-toolkit2
cd rknn-toolkit2
```

3. Check Python version (it is needed to select the correct `.whl` package):

```bash
python3 --version
```

4. Install the rknn-toolkit-lite2 package (example for Python 3.10 on aarch64):

```bash
pip3 install rknn-toolkit-lite2/packages/rknn_toolkit_lite2-*-cp310-*aarch64.whl
```

5. Copy the NPU runtime library and update the dynamic linker cache:

```bash
sudo cp rknpu2/runtime/Linux/librknn_api/aarch64/librknnrt.so /usr/lib/
sudo ldconfig
```

6. Installation verification
```bash
python3 -c "from rknnlite.api import RKNNLite; print('OK')"
ldconfig -p | grep rknnrt
```

7. Test script creation:
```
cat > ~/tirocinio/npu_test.py << 'EOF'
import sys, numpy as np
from rknnlite.api import RKNNLite
MODEL = sys.argv[1]
rknn = RKNNLite()
assert rknn.load_rknn(MODEL) == 0, 'load_rknn fallito'
assert rknn.init_runtime() == 0, 'init_runtime fallito'   # gira sulla NPU
out = rknn.inference(inputs=[np.zeros((1,224,224,3), np.uint8)])
print('INFERENZA OK - shape output:', [o.shape for o in out])
rknn.release()
EOF
```

8. Run the test script using the ResNet18 model for RK3588:

```
python3 ~/tirocinio/npu_test.py ~/tirocinio/rknn-toolkit2/rknn-toolkit-lite2/examples/resnet18/resnet18_for_rk3588.rknn
```

## MMIO tracing

All debugfs operations require root privileges. Access the board and open a root shell:

```bash
ssh orangepi@<board-ip>
sudo -i
```

Tracer selection and probe inspection:
```bash
cd /sys/kernel/debug/tracing
echo hwiotrace > current_tracer
cat current_tracer
cat options/hwio_available_probes   # look for the row that starts with '102'
dmesg | grep -i 'RKNPU\|npu@fdab'   # NPU init confirmation
```

After tracer selection, only the CPU 0 should be active:

```bash
cat /sys/devices/system/cpu/online #0 should be displayed
```

Probe NPU arming:
```bash
echo > trace            # empty buffer
echo 1 > tracing_on
echo 102 > options/hwio_id_set_filter   # arm MMIO pages
dmesg | tail -8         # rows 'add_khwio_fault_page f->addr=...' should be displayed
grep '^102 ' options/hwio_available_probes   # STATE must be equal to TRACING

```

Inference execution (**NOT AS ROOT**):
```bash
su orangepi -c 'python3 ~/tirocinio/npu_test.py \
  ~/tirocinio/rknn-toolkit2/rknn-toolkit-lite2/examples/resnet18/resnet18_for_rk3588.rknn'
```


The `R/W` events appear in the trace file in `mmiotrace` format (with rows starting with R or W). The `START/END` rows are context markers instead (they must be filtered out).
```bash
cd /sys/kernel/debug/tracing
grep -vE '^START|^END|^#' trace | head -40
grep -vcE '^START|^END|^#' trace
```

<img width="815" height="327" alt="image" src="https://github.com/user-attachments/assets/cacdb9a1-34dc-4dae-91a5-e9c54200a586" />

The format of each MAP (new MMIO region mapping) row is:

```bash
MAP  timestamp  map_id  0x0  vaddr  size  ctx  0x0  0
```

The format of each R/W row is:

```bash
R/W width timestamp map_id offset vaddr value PC
```

Example of MAP:
```bash
MAP 4427.42 1 0x0 0xffffffd0113a0000 0x10000 0xc9440 0x0 0 → 64 KB region (0x10000), context 0xc9440.
```

Example of read:
```bash
R 4 4437.771051 3 0x0 0xffffffd0113a0000 0x46495245 0xffffffd0095ac9b8 0
```
- R = 4-byte read
- offset 0x0 = first NPU register
- value `0x46495245` = "FIRE" (magic/version)
- PC `0x…95ac9b8` = instruction in `rknpu_get_hw_version`

The driver reads the register at offset 0 and gets the real value  `FIRE`.

To disable tracing (you must be root):
```bash
echo 0 > /sys/kernel/debug/tracing/tracing_on
echo nop > /sys/kernel/debug/tracing/current_tracer
echo "current_tracer=$(cat /sys/kernel/debug/tracing/current_tracer)"
sleep 2
echo "--- board alive? ---"; uptime
```

After the tracing has been disabled, all the cores should be active:

```bash
cat /sys/devices/system/cpu/online #0-7 should be displayed
```

## Running the first fuzzing experiment

Run the `cli.py` script which reads the trace file generated by the `hwiotrace` tracer during a real inference and generates the binary seed file(s).

```bash
cd ~/periscope-npu/periscope/host/
python3 cli.py monitor --parse ~/periscope-npu/npu_trace_map.txt --generate-seed ~/periscope-npu/seeds_npu
```

Cross-compile the executor:

```bash
cd ~/periscope-npu/periscope
mkdir -p bin/arm64
CXX=~/periscope-npu/orangepi-build/toolchains/gcc-arm-11.2-2022.02-x86_64-aarch64-none-linux-gnu/bin/aarch64-none-linux-gnu-g++
"$CXX" -static -O2 -o bin/arm64/executor executor/executor.cc
file bin/arm64/executor   # deve dire ELF 64-bit ... ARM aarch64 ... statically linked
```

Push on board:

```bash
cd ~/periscope-npu/periscope
python3 host/cli.py push --executables
# oppure diretto:
scp bin/arm64/executor root@<board-ip>:/home/orangepi/periscope/executor
```

Starting from the real seed previously generated (12 bytes: FIRE = 0x46 49 52 45, then 0x00000000 and 0x00000200), only the first value is replaced with `0xDEADBEEF`. The remaining bytes are left untouched, so that the only corrupted register is the first one read:

```bash
cd ~/periscope-npu/
python3 -c "
real=open('seeds_npu/ctx:0xc9400/size:12.00','rb').read()
bad=bytes([0xDE,0xAD,0xBE,0xEF])+real[4:]
open('/tmp/bad_seed','wb').write(bad)
"
scp /tmp/bad_seed root@<board-ip>:/home/orangepi/periscope/bad_seed
ssh root@<board-ip> 'xxd /home/orangepi/periscope/bad_seed'
```

Execution on board with root privileges : arm NPU probe and run executor with "bad" seed:

```bash
ssh root@<board-ip> '
cd /sys/kernel/debug/tracing
echo hwiotrace > current_tracer; echo > trace
echo 1 > tracing_on; echo 102 > options/hwio_id_set_filter
cd /home/orangepi/periscope
./executor bad_seed
echo "EXIT=$?"
echo "===== dmesg: fuzzing rows (injected value) ====="
dmesg | grep -i "fuzzing" | head -15
echo "===== dmesg: driver rknpu reactions ====="
dmesg | grep -iE "rknpu|version|invalid|unsupport|error|fail" | grep -viE "khwio|hwiotrace|add_khwio" | tail -20
'
```

## Future works and concluding notes

**DMA CONSIST porting**

The `DMA_CONSIST` mechanism intercepts drivers that allocate DMA buffers by using the standard DMA API (`dma_alloc_coherent` / `dma_alloc_attr`). However, NPU buffers are not intercepted because:
* `rknpu` gets non-contiguous pages by calling `drm_gem_get_pages()` and maps them with `vmap()` at a contiguous virtual address (`kv_addr`), bypassing `dma_alloc_coherent`
* `kv_addr` should be armed: a hook in the DRM/GEM path is needed
* The extension is possible, but the threat model would differ from PERISCOPE's standard threat model (malicious hardware that sends data to the driver). The task buffer is read by userspace and not by the driver, so the threat model would become a malicious userspace that sends data to the driver.

**DMA streaming porting not possible for NPU driver**

`dma_sync_single_for_cpu()` is invoked by userspace through the `MEM_SYNC` ioctl. The kernel driver doesn't access those buffers, so PERISCOPE cannot intercept any reads.


## References

The following paper is referenced in this project:

```bash
@inproceedings{song2019periscope,
  title =        {{PeriScope}: An Effective Probing and Fuzzing Framework for
                  the Hardware-{OS} Boundary},
  author =       {Song, Dokyung and Hetzelt, Felicitas and Das, Dipanjan and
                  Spensky, Chad and Na, Yeoul and Volckaert, Stijn and Vigna,
                  Giovanni and Kruegel, Christopher and Seifert, Jean-Pierre and
                  Franz, Michael},
  booktitle =    {Network and Distributed System Security Symposium (NDSS)},
  year =         {2019}
}
```
