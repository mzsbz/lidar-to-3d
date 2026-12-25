{
  description = "lidar-to-3d: LiDAR point clouds to textured meshes";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs =
    { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      # The minor version Blender embeds, so one syntax level holds for the
      # package and for scripts that run inside Blender.
      python = pkgs.python313;

      mkDevShell = extraPackages: pkgs.mkShell {
        packages = [
          python
          pkgs.uv
          pkgs.ruff
          pkgs.pyright
          pkgs.chromium
          (pkgs.callPackage ./nix/gltf-validator.nix { })
        ] ++ extraPackages;

        # uv installs the packages, Nix supplies the interpreter.
        UV_PYTHON = "${python}/bin/python3.13";
        UV_PYTHON_DOWNLOADS = "never";

        # Playwright's own browser and its own Node do not start on NixOS.
        PLAYWRIGHT_CHROMIUM = pkgs.lib.getExe pkgs.chromium;
        PLAYWRIGHT_NODEJS_PATH = pkgs.lib.getExe pkgs.nodejs-slim;

        # System libraries the prebuilt wheels of Open3D and Pillow link against, then the
        # host's NVIDIA driver, which cannot come from Nix. CI has no driver, so
        # Open3D runs on the CPU there.
        LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
          pkgs.stdenv.cc.cc.lib
          pkgs.libGL
          pkgs.libx11
          pkgs.libidn2
          pkgs.libusb1
          pkgs.udev
          pkgs.zlib
        ] + ":/run/opengl-driver/lib";
      };
    in
    {
      # Blender is kept out of the shared packages: it is a large download that
      # no binary cache holds, and CI runs only the checks that do without it.
      # `scripts/project.sh` enters `ci` when it is given `--ci`.
      devShells.${system} = {
        default = mkDevShell [ (pkgs.callPackage ./nix/blender.nix { }) ];
        ci = mkDevShell [ ];
      };
    };
}
