"""Repair the inherited working directory and transactional directory swap in TEST setup."""
def once(s,old,new):
    assert s.count(old)==1, old
    return s.replace(old,new)

def patch(s):
    s=s.replace('\r\n','\n').replace('2.2.1','2.2.2')
    # The incoming installer can inherit the OLD application's installation folder as cwd.
    s=once(s,'[STAThread] public static int Main(string[] args) {\n        try{','[STAThread] public static int Main(string[] args) {\n        try{\n            string previousCwd=Environment.CurrentDirectory;\n            Directory.SetCurrentDirectory(Path.GetDirectoryName(Self));\n            Note("Start 2.2.2; current folder released: "+previousCwd+" -> "+Environment.CurrentDirectory);')
    s=once(s,'    static string Install(string input,bool desktop,bool test,Action<string,int> progress) {', '''    static bool IsTransient(Exception e) {return e is IOException && (((uint)e.HResult & 0xFFFF)==32 || ((uint)e.HResult & 0xFFFF)==33 || ((uint)e.HResult & 0xFFFF)==5) || e is UnauthorizedAccessException;}
    static void MoveWithRetry(string source,string destination,string label,Action<string,int> progress) {
        var until=DateTime.UtcNow.AddSeconds(15); int attempt=0;
        Note(label+": "+source+" -> "+destination);
        while(true){
            try{Directory.Move(source,destination);Note(label+" OK");return;}
            catch(Exception e){
                if(!IsTransient(e))throw;
                Note(label+" retry "+(++attempt)+"; source="+source+"; destination="+destination+"; HRESULT="+e.HResult.ToString("X8")+"; "+e.Message);
                if(DateTime.UtcNow>=until)throw new IOException("Windows удерживает папку: "+source+". Закройте ЕЦТ Переводы и окна Проводника с этой папкой; затем повторите установку. Подробности: "+Log,e);
                progress("Ожидание освобождения папки…",90); System.Threading.Thread.Sleep(300);
            }
        }
    }
    static string Install(string input,bool desktop,bool test,Action<string,int> progress,bool allowExisting=false) {
        using(var mutex=new System.Threading.Mutex(false,@"Local\\"+AppKey+"-setup-lock")){
            bool owned=false;
            try {try{owned=mutex.WaitOne(0);}catch(System.Threading.AbandonedMutexException){owned=true;}if(!owned)Fail("Уже запущен другой установщик ЕЦТ. Закройте его и повторите установку.");return InstallLocked(input,desktop,test,progress,allowExisting);}
            finally {if(owned)mutex.ReleaseMutex();}
        }
    }
    static string InstallLocked(string input,bool desktop,bool test,Action<string,int> progress,bool allowExisting) {''')
    s=once(s,'string target=Validate(input,test);AppClosed();','string target=Validate(input,test&&!allowExisting);AppClosed();')
    s=once(s,'Compat(stage,report);AppClosed();Validate(target,test);','Compat(stage,report);AppClosed();Validate(target,test&&!allowExisting);')
    s=once(s,'progress("Установка приложения…",90);if(Directory.Exists(target)){backup=Path.Combine(parent,".ECT-backup-"+id);Directory.Move(target,backup);}try{Directory.Move(stage,target);committed=true;}catch{if(backup!=null&&!Directory.Exists(target))Directory.Move(backup,target);throw;}', '''progress("Установка приложения…",90);
            if(Directory.Exists(target)){
                backup=Path.Combine(parent,".ECT-backup-"+id);
                MoveWithRetry(target,backup,"Backup existing installation",progress);
            }
            try{MoveWithRetry(stage,target,"Publish new installation",progress);committed=true;}
            catch(Exception installError){
                if(backup!=null&&!Directory.Exists(target)){
                    try{MoveWithRetry(backup,target,"Restore previous installation",progress);}
                    catch(Exception recoveryError){Note("ROLLBACK FAILED; previous installation retained at "+backup+"; "+recoveryError);throw new IOException("Не удалось заменить папку. Предыдущая версия сохранена: "+backup+". Не удаляйте её. Журнал: "+Log,installError);}
                }else if(backup!=null){Note("Recovery required; previous installation retained at "+backup);throw new IOException("Предыдущая версия сохранена: "+backup+". Не удаляйте её. Журнал: "+Log,installError);}
                throw;
            }''')
    s=once(s,'static int RunTest(string target,string report) {try{string warning=Install(target,false,true,(s,p)=>{});','static int RunTest(string target,string report,bool upgrade=false) {try{string warning=Install(target,false,true,(s,p)=>{},upgrade);')
    s=once(s,'if(args.Length==3&&args[0]=="--ci-install")return RunTest(args[1],args[2]);','if(args.Length==3&&(args[0]=="--ci-install"||args[0]=="--ci-upgrade"))return RunTest(args[1],args[2],args[0]=="--ci-upgrade");')
    return s
