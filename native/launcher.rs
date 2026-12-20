//! Portable preview. Only the adjacent runtime can start the bundled desktop.
#![windows_subsystem = "windows"]
#![forbid(unsafe_code)]

use std::{env, fs, io, process::Command};

fn launch() -> io::Result<()> {
    let exe = env::current_exe()?;
    let root = exe.parent().ok_or(io::ErrorKind::NotFound)?;
    let check = env::args_os().nth(1).as_deref() == Some("--selftest".as_ref());
    let runtime = if check { "python.exe" } else { "pythonw.exe" };
    let mut child = Command::new(root.join("runtime").join(runtime));
    child
        .current_dir(root)
        .args(["-I", "-B", "-X", "utf8", "-m", "atlas_desktop", "--studio"]);
    if check {
        let output = child.arg("--selftest").output()?;
        io::Write::write_all(&mut io::stdout(), &output.stdout)?;
        if !output.status.success() {
            return Err(io::Error::new(
                io::ErrorKind::Other,
                String::from_utf8_lossy(&output.stderr).to_string(),
            ));
        }
    } else {
        child.spawn()?;
    }
    Ok(())
}

fn main() {
    if let Err(error) = launch() {
        if let Some(base) = env::var_os("LOCALAPPDATA") {
            let folder = std::path::Path::new(&base).join("AtlasGenesisStudio");
            let _ = fs::create_dir_all(&folder);
            let _ = fs::write(folder.join("launcher.log"), error.to_string());
        }
        std::process::exit(1);
    }
}
