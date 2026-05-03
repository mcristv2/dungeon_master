# ComfyUI on a remote Windows GPU (e.g. GeForce 1080 Ti)

This project’s source art lives under `data/originals` (mostly PDFs). For **local AI image generation** driven by **reference images** and **scene prompts**, a practical setup is **ComfyUI** on the machine that has the NVIDIA GPU, with **SDXL-class** models and **IP-Adapter** (or equivalent) workflows. This document describes installing and **accessing** that stack when the GPU host runs **Windows**.

**Target hardware (example):** NVIDIA GeForce **1080 Ti** (~**11 GB** VRAM) — well suited to **SDXL** with sensible resolution and optional ControlNet / IP-Adapter stacks; start conservative and raise resolution after a workflow is stable.

---

## 1. On the Windows GPU machine

### Drivers

- Install the latest **NVIDIA** driver (Game Ready or Studio).
- Reboot if Windows Update recently changed the display/GPU stack.

### Python

- Install **64-bit Python 3.10 or 3.11** and enable **Add to PATH**.
- Avoid untested very new Python versions unless your ComfyUI checkout explicitly supports them.

### Git

- Install **Git for Windows** for cloning and updating ComfyUI.

### Clone ComfyUI

Example layout:

```text
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
```

### PyTorch (CUDA build)

1. Create and activate a **virtual environment** (recommended).
2. Install PyTorch with CUDA using the command generator:  
   [https://pytorch.org/get-started/locally/](https://pytorch.org/get-started/locally/)
3. Install ComfyUI dependencies:

```text
pip install -r requirements.txt
```

### Run ComfyUI (localhost only)

Bind to **loopback** so the UI is not accidentally exposed on the LAN. From the `ComfyUI` directory:

```text
python main.py --listen 127.0.0.1 --port 8188
```

Confirm in a browser **on that PC**: [http://127.0.0.1:8188](http://127.0.0.1:8188)

### Models (minimal)

- **Checkpoints:** place SDXL (or other) `.safetensors` under `ComfyUI\models\checkpoints\`.
- **IP-Adapter / ControlNet:** paths depend on installed custom nodes; **ComfyUI Manager** usually documents expected folders (e.g. under `models\`).

### Custom nodes (reference-driven workflows)

- Install **ComfyUI Manager** and use it to add nodes for **IP-Adapter** (or current maintained alternatives) so you can condition generations on **reference PNGs** (style / image prompt).
- For **layout** control, add **ControlNet** models and nodes as needed.

### VRAM notes (11 GB)

- Prefer a single strong **SDXL** checkpoint to start; add adapters incrementally.
- Use **moderate resolution** (e.g. around **1024×1024**, or lower if you stack multiple conditioners).
- If you hit CUDA OOM, reduce resolution or enable ComfyUI **low VRAM** options before changing hardware.

### Source material from this repo

- `data/originals` is largely **PDFs**; diffusion models need **raster images**. Export pages or panels to **PNG** (or sync pre-exported art) onto the GPU machine and load those files in ComfyUI reference / img2img nodes.

---

## 2. Using the UI from another computer (SSH port forward)

Expose ComfyUI only on **127.0.0.1** on the Windows host (as above). From your **client** machine (laptop/desktop with an SSH client):

```text
ssh -L 8188:127.0.0.1:8188 YOUR_USER@REMOTE_WINDOWS_IP
```

Then open **on the client**: [http://127.0.0.1:8188](http://127.0.0.1:8188)  
Traffic is tunneled to ComfyUI on the remote Windows box.

### Windows OpenSSH Server (GPU host)

On the **remote Windows** machine:

- Install **OpenSSH Server** (Settings → Apps → Optional features, or equivalent).
- Start and set the **sshd** service to start automatically.
- Configure Windows Firewall to allow **SSH** (port 22) from **trusted** IPs only.

**Security:** Do not run ComfyUI with `--listen 0.0.0.0` on an untrusted network without additional protection (VPN, firewall, authentication).

### Alternative: RDP

You can run ComfyUI entirely inside a **Remote Desktop** session on the GPU PC. The SSH tunnel pattern is still preferred if you want the Web UI to behave like a local tab without full desktop sharing.

---

## 3. Optional: this repo’s web gallery

The Dungeon Master Studio UI can list and preview files under `data/originals` (see `/gallery` when `python -m dungeon_master.web.server` is running). That is **not** a substitute for ComfyUI; it only helps browse originals before exporting reference PNGs.

---

## 4. References

- ComfyUI: [https://github.com/comfyanonymous/ComfyUI](https://github.com/comfyanonymous/ComfyUI)
- PyTorch install: [https://pytorch.org/get-started/locally/](https://pytorch.org/get-started/locally/)
