#!/bin/sh
set -eu
cd "$(dirname "$0")"
./node_modules/.bin/esbuild engine.js --bundle --platform=browser --format=iife --global-name=TutorMath --minify --legal-comments=inline --outfile=../ngt/vendor/math.js
printf '\nif(typeof module!=="undefined")module.exports=TutorMath;\n' >> ../ngt/vendor/math.js
