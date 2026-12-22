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
    in
    {
      devShells.${system}.default = pkgs.mkShell {
        packages = [
          python
          pkgs.uv
          pkgs.ruff
          pkgs.pyright
          (pkgs.callPackage ./nix/blender.nix { })
        ];

        # uv installs the packages, Nix supplies the interpreter.
        UV_PYTHON = "${python}/bin/python3.13";
        UV_PYTHON_DOWNLOADS = "never";

        # System libraries the prebuilt Open3D wheel links against, then the
        # host's NVIDIA driver, which cannot come from Nix. Where there is no
        # driver, as in CI, Open3D and Blender run on the CPU.
        LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
          pkgs.stdenv.cc.cc.lib
          pkgs.libGL
          pkgs.libx11
          pkgs.libidn2
          pkgs.libusb1
          pkgs.udev
        ] + ":/run/opengl-driver/lib";
      };
    };
}
