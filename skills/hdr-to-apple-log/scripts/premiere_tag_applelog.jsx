// Tags every clip from FOLDER in the ACTIVE Premiere project as Apple Log / Rec. 2020. No hand step.
// Run through the Premiere MCP's execute_extendscript (it wraps the text in a function, hence the returns),
// with __FOLDER__ replaced by the --out folder of hdr_to_applelog.py and __SEED__ by this skill's assets folder.
// Why a seed: Premiere's script can copy a colour space from a clip but cannot create one by name
// (setOverrideColorSpace refuses a string, getOverrideColorSpaceList is broken in 26.5). The seed project holds one
// tiny clip already tagged Apple Log in its project file (code 9,1050 = Apple Log / Rec. 2020).
// The seed's video file does not need to be found: Premiere copies the colour space from the offline clip too
// (checked on Premiere 27.0). It is opened beside the user's project, its colour space is copied, and it is closed again unchanged.
var FOLDER = "__FOLDER__", SEED = "__SEED__/applelog-seed.prproj";
var target = app.project, tname = target.name, items = [], out = [];
function walk(b) {
  for (var i = 0; i < b.children.numItems; i++) {
    var c = b.children[i];
    if (c.type == 2) walk(c);
    else if (c.type == 1 && !c.isSequence()) {
      var p = ""; try { p = c.getMediaPath(); } catch (e) {}
      if (p.indexOf(FOLDER) == 0) items.push(c);
    }
  }
}
walk(target.rootItem);
if (!items.length) return "no clips from " + FOLDER + " in " + tname;
// Open a temporary copy: a newer Premiere upgrades a project's format and saves it in place on open.
var tmp = new File(Folder.temp.fsName + "/applelog-seed-" + new Date().getTime() + ".prproj");
if (!new File(SEED).copy(tmp.fsName)) return "could not copy the seed from " + SEED;
app.openDocument(tmp.fsName, true, true, true, true);
var seed = null;
for (var i = 0; i < app.projects.numProjects; i++) if (/^applelog-seed-\d+(_\d+)?\.prproj$/.test(app.projects[i].name)) seed = app.projects[i];   // a newer Premiere may add _1 when it converts
if (!seed) return "seed project did not open: " + SEED;
var cs = seed.rootItem.children[0].getColorSpace();
if (!/Apple Log/i.test(cs.name)) { seed.closeDocument(0, 0); tmp.remove(); return "seed clip reads " + cs.name + ", not Apple Log: stop"; }
var fixed = 0;
for (var i = 0; i < items.length; i++) {
  if (!/Apple Log/i.test(items[i].getColorSpace().name)) { items[i].setOverrideColorSpace(cs); fixed++; }
  out.push(items[i].name + ": " + items[i].getColorSpace().name);
}
seed.closeDocument(0, 0); tmp.remove();        // the shipped seed is never opened, so it never changes
for (var i = 0; i < app.projects.numProjects; i++) if (app.projects[i].name == tname) app.project = app.projects[i];
return "tagged " + fixed + " of " + items.length + " in " + tname + " | " + out.join(" ; ");
