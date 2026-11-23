# periscope-rk3588-npu
Porting PeriScope (hardware↔driver MMIO fuzzer) to Linux 5.10 ARM64 to fuzz the RK3588 NPU driver (rknpu) on Orange Pi 5 Plus


## Requirements

- Host: Ubuntu 22.04 LTS (e.g. a VMware virtual machine)
- Build system : orangepi-build  with the `orange-pi-5.10-rk35xx` kernel tree (branch: legacy, rk3588)



# Setup 

```bash
sudo apt-get update
sudo apt-get install -y git
sudo apt install -y git wget curl rsync sudo bc bison flex build-essential gcc g++ make cmake patch unzip zip cpio file kmod libncurses-dev libssl-dev libelf-dev device-tree-compiler python3 python3-pip python3-setuptools qemu-user-static binfmt-support debootstrap parted dosfstools e2fsprogs lz4 lzop u-boot-tools
git clone https://github.com/orangepi-xunlong/orangepi-build.git -b next
```
