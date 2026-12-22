# Blender as blender.org ships it, with the Cycles CUDA and OptiX kernels
# compiled in. The nixpkgs build leaves them out, and its CUDA variant is not in
# cache.nixos.org, so every machine would compile Blender itself.
{
  lib,
  stdenv,
  fetchurl,
  autoPatchelfHook,
  libdrm,
  libGL,
  libice,
  libsm,
  libx11,
  libxcursor,
  libxext,
  libxfixes,
  libxi,
  libxkbcommon,
  libxrandr,
  libxrender,
  libxt,
  libxxf86vm,
  ncurses,
  numactl,
  udev,
  wayland,
  zlib,
}:
stdenv.mkDerivation (finalAttrs: {
  pname = "blender-bin";
  version = "5.2.3";

  # Published in blender-<version>.sha256 next to the archive.
  src = fetchurl {
    url = "https://download.blender.org/release/Blender${lib.versions.majorMinor finalAttrs.version}/blender-${finalAttrs.version}-linux-x64.tar.xz";
    hash = "sha256-eEhsAYtEQ+/l51q1TCkO2MFauv0km4YsLJziUwqRjuw=";
  };

  nativeBuildInputs = [ autoPatchelfHook ];
  buildInputs = [
    stdenv.cc.cc.lib
    libdrm
    libGL
    libice
    libsm
    libx11
    libxcursor
    libxext
    libxfixes
    libxi
    libxkbcommon
    libxrandr
    libxrender
    libxt
    libxxf86vm
    ncurses
    numactl
    udev
    wayland
    zlib
  ];
  # Loaded by name at run time, so patchelf cannot see them.
  runtimeDependencies = [
    libGL
    libxkbcommon
    wayland
  ];

  autoPatchelfIgnoreMissingDeps = [
    # The host's NVIDIA driver, found through LD_LIBRARY_PATH.
    "libcuda.so.1"
    # Optional: AMD and Intel GPUs, sound, desktop messages, OpenGL ES 1, Steam.
    "libamdhip64.so.*"
    "libze_loader.so.1"
    "libasound.so.2"
    "libjack.so.0"
    "libpulse.so.0"
    "libdbus-1.so.3"
    "libGLES_CM.so.1"
    "libsteam_api.so"
  ];

  dontConfigure = true;
  dontBuild = true;
  dontStrip = true;

  installPhase = ''
    runHook preInstall
    mkdir -p $out/opt $out/bin
    cp -r . $out/opt/blender
    ln -s $out/opt/blender/blender $out/bin/blender
    runHook postInstall
  '';

  meta.mainProgram = "blender";
})
