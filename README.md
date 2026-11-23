# periscope-rk3588-npu
Porting PeriScope (hardware↔driver MMIO fuzzer) to Linux 5.10 ARM64 to fuzz the RK3588 NPU driver (rknpu) on Orange Pi 5 Plus


## Requirements

- Host: Ubuntu 22.04 LTS (e.g. a VMware virtual machine)
- Build system : orangepi-build  with the `orange-pi-5.10-rk35xx` kernel tree (branch: legacy, rk3588)
