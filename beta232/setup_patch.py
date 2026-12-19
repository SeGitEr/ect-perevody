def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:160]!r}: {s.count(a)}")
    return s.replace(a,b)
def patch_setup(s):
    s=s.replace('\r\n','\n').replace('2.3.1','2.3.2')
    s=once(s,'    static bool IsTransient(Exception e)',r'''    [System.Runtime.InteropServices.DllImport("kernel32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode,SetLastError=true)]
    static extern uint GetLongPathName(string shortPath,StringBuilder buffer,uint size);
    static string CanonicalExe(string file) {
        if(String.IsNullOrEmpty(file))return null;
        if(file.StartsWith(@"\\?\",StringComparison.Ordinal))file=file.Substring(4);
        var b=new StringBuilder(32768);uint n=GetLongPathName(file,b,(uint)b.Capacity);
        return n>0&&n<b.Capacity?b.ToString():Path.GetFullPath(file);
    }
    static bool SameExe(string a,string b){return b!=null&&String.Equals(CanonicalExe(a),CanonicalExe(b),CI);}
    static void CloseForInstall(string target,bool test,Action<string,int> progress) {
        string wanted=Path.Combine(target,Exe);
        string previous=ReadLocation(AppKey);
        if(!String.IsNullOrEmpty(previous))previous=Path.Combine(previous,Exe);
        var until=DateTime.UtcNow.AddSeconds(test?30:180);
        var signalled=new HashSet<int>();
        while(true){
            bool running=false,legacy=false;
            foreach(var p in Process.GetProcesses()){
                using(p) {
                    try {
                        if(!p.ProcessName.StartsWith("ECT_Perevody",CI))continue;
                        if(p.HasExited||p.SessionId!=Process.GetCurrentProcess().SessionId)continue;
                        string file=p.MainModule.FileName;
                        Note("Candidate "+p.Id+" "+p.ProcessName+" "+file+"; target "+wanted);
                        if(!SameExe(file,wanted)&&!SameExe(file,previous))continue;
                        running=true;
                        if(signalled.Contains(p.Id))continue;
                        try{
                            using(var ev=System.Threading.EventWaitHandle.OpenExisting(@"Local\"+AppKey+"-close-"+p.Id))ev.Set();
                            signalled.Add(p.Id);Note("Requested safe application shutdown: "+p.Id);
                        }catch(System.Threading.WaitHandleCannotBeOpenedException){legacy=true;}
                    }catch(InvalidOperationException){if(!p.HasExited)throw;}
                }
            }
            if(!running)return;
            if(legacy){
                if(test)Fail("Legacy application needs a normal exit before upgrade.");
                if(MessageBox.Show("Открыта предыдущая сборка, которая ещё не поддерживает автоматическое завершение. Сохраните запись и выберите «Выход» в значке ЕЦТ рядом с часами. Затем нажмите «Повторить».",Name,MessageBoxButtons.RetryCancel,MessageBoxIcon.Information)!=DialogResult.Retry)Fail("Установка отменена. Предыдущая версия сохранена.");
                until=DateTime.UtcNow.AddSeconds(180);
            }
            if(DateTime.UtcNow>=until)Fail("ЕЦТ ещё сохраняет запись или завершает операцию. Дождитесь окончания и повторите установку. Файлы не изменены.");
            progress("Закрываем ЕЦТ безопасно…",1);System.Threading.Thread.Sleep(250);
        }
    }
    static bool IsTransient(Exception e)''')
    s=once(s,'string target=Validate(input,test&&!allowExisting);AppClosed();','string target=Validate(input,test&&!allowExisting);CloseForInstall(target,test,progress);')
    s=once(s,'Compat(stage,report);AppClosed();Validate(target,test&&!allowExisting);','Compat(stage,report);CloseForInstall(target,test,progress);Validate(target,test&&!allowExisting);')
    # checkbox opt-in; defer process launch until window closes and mutex releases
    s=once(s,'Text="Запустить программу после установки",Checked=true','Text="Запустить программу после установки",Checked=false')
    s=once(s,'bool busy=false,done=false;int result=0,last=-1;','bool uiTest=args.Length==3&&args[0]=="--ci-ui-install";if(uiTest){path.Text=args[1];desktop.Checked=false;launch.Checked=false;}string launchPath=null;bool busy=false,done=false;int result=0,last=-1;')
    s=once(s,'Install(path.Text,desktop.Checked,false,(msg,p)=>','Install(path.Text,desktop.Checked,uiTest,(msg,p)=>')
    s=once(s,'if(warning!=null)MessageBox.Show(warning,Name);if(launch.Checked)try{Process.Start(new ProcessStartInfo(Path.Combine(Normalize(path.Text),Exe)){WorkingDirectory=Normalize(path.Text),UseShellExecute=true});}catch(Exception ex){Note(ex.ToString());MessageBox.Show("Установлено, но не удалось запустить приложение: "+ex.Message,Name);}','if(warning!=null&&!uiTest)MessageBox.Show(warning,Name);if(launch.Checked)launchPath=Normalize(path.Text);if(uiTest)File.WriteAllText(args[2],"OK");')
    s=once(s,'MessageBox.Show(ex.Message+"\\n\\nЖурнал: "+Log,Name+" — Setup",MessageBoxButtons.OK,MessageBoxIcon.Error);','if(uiTest){File.WriteAllText(args[2],ex.ToString());}else MessageBox.Show(ex.Message+"\\n\\nЖурнал: "+Log,Name+" — Setup",MessageBoxButtons.OK,MessageBoxIcon.Error);')
    s=once(s,'if(!done)browse.Enabled=path.Enabled=desktop.Enabled=launch.Enabled=true;','if(done||uiTest)f.Close();else browse.Enabled=path.Enabled=desktop.Enabled=launch.Enabled=true;')
    s=once(s,'Application.Run(f);return result;','''if(uiTest)f.Shown+=(s,e)=>f.BeginInvoke(new Action(()=>install.PerformClick()));
            Application.Run(f);
            if(done&&launchPath!=null)try{Process.Start(new ProcessStartInfo(Path.Combine(launchPath,Exe)){WorkingDirectory=launchPath,UseShellExecute=true});}catch(Exception ex){Note(ex.ToString());MessageBox.Show("Установлено, но не удалось запустить приложение: "+ex.Message,Name);}
            return result;''')
    return s
