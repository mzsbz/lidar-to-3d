# The official glTF validator of the Khronos Group, as they publish it for JavaScript.
# Its native program for Linux is not used: once Nix has patched it, it no longer holds its
# own code, prints nothing and ends with 0 for every file, also for a broken one.
{
  lib,
  stdenvNoCC,
  fetchurl,
  nodejs-slim,
}:
stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "gltf-validator";
  version = "2.0.0-dev.3.10";

  src = fetchurl {
    url = "https://registry.npmjs.org/gltf-validator/-/gltf-validator-${finalAttrs.version}.tgz";
    hash = "sha512-odJ4k0tRkGXiDGn78yDBg+fBbAIvBnXxh3RwAta0emSxGtyagFE8B4xELB1oYe3S5RD8Ci3uZAsZaascH2LAEQ==";
  };

  dontConfigure = true;
  dontBuild = true;

  # Prints the whole report as JSON. With `maxIssues: 0` no message is left out.
  installPhase = ''
    runHook preInstall
    mkdir -p $out/lib/gltf-validator $out/bin
    cp -r . $out/lib/gltf-validator
    cat > $out/bin/gltf_validator <<EOF
    #!${lib.getExe nodejs-slim}
    const validator = require("$out/lib/gltf-validator");
    const file = require("node:fs").readFileSync(process.argv[2]);
    validator
      .validateBytes(new Uint8Array(file), { maxIssues: 0 })
      .then((report) => console.log(JSON.stringify(report, null, 2)));
    EOF
    chmod +x $out/bin/gltf_validator
    runHook postInstall
  '';

  meta.mainProgram = "gltf_validator";
})
