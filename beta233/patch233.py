"""Small, test-channel-only follow-up: default launch and contrast in Emerald."""
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:160]!r}: {s.count(a)}")
    return s.replace(a,b)

def patch_setup(s):
    s=s.replace('\r\n','\n').replace('2.3.2','2.3.3')
    # Launch by default, while leaving the option to deselect it.
    s=once(s,'Text="Запустить программу после установки",Checked=false','Text="Запустить программу после установки",Checked=true')
    s=once(s,'bool uiTest=args.Length==3&&args[0]=="--ci-ui-install";if(uiTest){path.Text=args[1];desktop.Checked=false;launch.Checked=false;}',
        'bool uiLaunch=args.Length==3&&args[0]=="--ci-ui-launch";bool uiTest=uiLaunch||(args.Length==3&&args[0]=="--ci-ui-install");if(uiTest){path.Text=args[1];desktop.Checked=false;if(!uiLaunch)launch.Checked=false;}')
    s=once(s,'if(done&&launchPath!=null)try{Process.Start(new ProcessStartInfo(Path.Combine(launchPath,Exe)){WorkingDirectory=launchPath,UseShellExecute=true});}catch(Exception ex){Note(ex.ToString());MessageBox.Show("Установлено, но не удалось запустить приложение: "+ex.Message,Name);}',
        r'''if(done&&launchPath!=null)try{
                var pi=new ProcessStartInfo(Path.Combine(launchPath,Exe)){WorkingDirectory=launchPath,UseShellExecute=true};
                if(uiTest){pi.Arguments="--shutdown-fixture \""+args[2]+".ready\"";pi.UseShellExecute=false;}
                using(var started=Process.Start(pi)){if(started==null)throw new InvalidOperationException("Windows не запустила приложение.");Note("Application launched after installer closed: "+started.Id);}
            }catch(Exception ex){Note(ex.ToString());if(uiTest){File.WriteAllText(args[2],ex.ToString());return 2;}MessageBox.Show("Установлено, но не удалось запустить приложение: "+ex.Message,Name);}''')
    return s

def patch_app(s):
    # The test fixture verifies that the launch is actually made after the setup mutex is released.
    s=once(s,'def shutdown_fixture(path):\n    import tempfile','def shutdown_fixture(path):\n    import tempfile\n    assert not setup_in_progress(),"Installer still holds the setup mutex"')
    s=once(s,'shutdown=SetupShutdown(w);assert shutdown.handle\n        Path(path).write_text','shutdown=SetupShutdown(w);assert shutdown.handle\n        w.show();app.processEvents();assert w.isVisible()\n        Path(path).write_text')
    # The depth treatment is local to Emerald; preserve all other themes.
    s=once(s,'else:top=QColor("#FFFFFF");bottom=QColor(t["selection"])','else:top=QColor("#FFFFFF");bottom=QColor(t["selection"])\n    emerald=normalize_theme(theme)=="Emerald Depth"\n    if emerald:top=QColor("#F8FAF5");bottom=QColor("#C8D6CB")')
    s=once(s,'edge.setAlpha(138 if dark else 85)','edge.setAlpha(138 if dark else 165 if emerald else 85)')
    s=once(s,'hi.setAlpha(70 if dark else 170)','hi.setAlpha(70 if dark else 110 if emerald else 170)')
    compile(s,'aurora.py','exec')
    return s

def patch_themes(s):
    lines=s.splitlines(keepends=True)
    index=next(i for i,line in enumerate(lines) if line.startswith('"Emerald Depth":dict('))
    lines[index]='"Emerald Depth":dict(bg="#F1F4F1",text="#1B372B",label="#3B5549",button="#2B654D",border="#B9C9BD",hover="#E0E8DF",hoverborder="#547961",disabled="#E5EBE5",muted="#63776A",field="#FBFCFA",selection="#CFDED1",accent="#225E44",heading="#285A44",primary="#285F47",primaryborder="#49745A",pressed="#D2E0D3",track="#DCE5DD",buttontext="#244D39",panel="#D9E5D9",pulse="#A53E53",secondary="#367184",gradient="#EDEFE6"),\n'
    return ''.join(lines)
