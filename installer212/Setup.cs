using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Reflection;
using System.Drawing;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using Microsoft.Win32;
[assembly: AssemblyTitle("ECT Perevody Setup")]
[assembly: AssemblyCompany("Oh My God")]
[assembly: AssemblyVersion("2.1.2.0")]
[assembly: AssemblyFileVersion("2.1.2.0")]

static class Setup {
#if BETA
    const string Name="ЕЦТ Переводы TEST", Exe="ECT_Perevody_Beta.exe", Folder="ECT Perevody Beta", Data="ECT_Perevody_Beta", AppKey="ECT-Perevody-Aurora-Beta", OtherKey="ECT-Perevody-Aurora", OtherFolder="ECT Perevody", OtherData="ECT_Perevody";
#else
    const string Name="ЕЦТ Переводы", Exe="ECT_Perevody.exe", Folder="ECT Perevody", Data="ECT_Perevody", AppKey="ECT-Perevody-Aurora", OtherKey="ECT-Perevody-Aurora-Beta", OtherFolder="ECT Perevody Beta", OtherData="ECT_Perevody_Beta";
#endif
    const string Version="2.1.2", KeyPrefix=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\";
    static readonly string Self=Assembly.GetExecutingAssembly().Location;
    static readonly string Local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    static readonly string OAuth=Path.Combine("_internal","google_oauth_client.json");
    static readonly string Log=Path.Combine(Path.GetTempPath(),AppKey+"-setup.log");
    static readonly StringComparison CI=StringComparison.OrdinalIgnoreCase;
    static void Note(string s) {try {File.AppendAllText(Log,DateTime.Now.ToString("s")+" "+s+Environment.NewLine,Encoding.UTF8);} catch {}}
    static void Fail(string s) {throw new InvalidOperationException(s);}
    static string ReadLocation(string key) {using(var k=Registry.CurrentUser.OpenSubKey(KeyPrefix+key))return k==null?null:k.GetValue("InstallLocation") as string;}
    static string Normalize(string p) {if(String.IsNullOrWhiteSpace(p))Fail("Выберите папку установки.");p=p.Trim().Trim('"');if(p.Length<3||!Char.IsLetter(p[0])||p[1]!=':'||p[2]!='\\')Fail("Укажите полный путь на локальном диске.");p=Path.GetFullPath(p).TrimEnd('\\');if(p.Length<=2)Fail("Выберите отдельную папку, а не корень диска.");return p;}
    static bool Overlap(string a,string b) {if(String.IsNullOrEmpty(b))return false; b=Path.GetFullPath(b).TrimEnd('\\');return a.Equals(b,CI)||a.StartsWith(b+"\\",CI)||b.StartsWith(a+"\\",CI);}
    static void NoLinks(string path) {for(var d=new DirectoryInfo(path);d!=null;d=d.Parent)if(d.Exists&&(d.Attributes&FileAttributes.ReparsePoint)!=0)Fail("Папка находится в символической ссылке. Выберите обычную папку.");}
    static void TreeNoLinks(string path) {foreach(var p in Directory.EnumerateFileSystemEntries(path)){if((File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)Fail("В старой папке есть символическая ссылка. Выберите новую папку.");if(Directory.Exists(p))TreeNoLinks(p);}}
    static bool IsApp(string p) {return File.Exists(Path.Combine(p,Exe))&&File.Exists(Path.Combine(p,"_internal","python312.dll"));}
    static string Validate(string path,bool test) {
        string p=Normalize(path);NoLinks(p);if(File.Exists(p))Fail("По выбранному пути уже существует файл.");
        if(!Directory.Exists(Path.GetPathRoot(p)))Fail("Выбранный диск недоступен.");
        if(Overlap(p,Path.Combine(Local,Data))||Overlap(p,Path.Combine(Local,OtherData))||Overlap(p,Path.Combine(Local,"Programs",OtherFolder))||Overlap(p,ReadLocation(OtherKey)))Fail("Папка программы не должна совпадать с другой версией или пользовательскими данными.");
        string old=ReadLocation(AppKey);if(!String.IsNullOrEmpty(old)&&!p.Equals(Path.GetFullPath(old).TrimEnd('\\'),CI)&&Overlap(p,old))Fail("Выберите папку вне старой установки.");
        if(Directory.Exists(p)&&Directory.EnumerateFileSystemEntries(p).Any()){
            if(test||!IsApp(p)||File.Exists(Path.Combine(p,Exe=="ECT_Perevody.exe"?"ECT_Perevody_Beta.exe":"ECT_Perevody.exe")))Fail("Выберите пустую папку или папку этой версии ЕЦТ Переводы.");
            var allowed=new HashSet<string>(new[]{Exe,"_internal","README.txt","Uninstall.exe"},StringComparer.OrdinalIgnoreCase);
            if(Directory.EnumerateFileSystemEntries(p).Any(x=>!allowed.Contains(Path.GetFileName(x))))Fail("В папке есть посторонние файлы. Чтобы сохранить их, выберите новую папку.");
            TreeNoLinks(p);
        }
        if(Self.StartsWith(p+"\\",CI))Fail("Переместите установщик из папки устанавливаемой программы.");
        return p;
    }
    class Footer {public long Offset,Size; public byte[] Hash; public bool Company;}
    static Footer ReadFooter(Stream f) {if(f.Length<56)Fail("Файл установщика неполный.");f.Position=f.Length-56;var r=new BinaryReader(f);string magic=Encoding.ASCII.GetString(r.ReadBytes(8));long offset=r.ReadInt64(),size=r.ReadInt64();byte[] hash=r.ReadBytes(32);if((magic!="ECTSET01"&&magic!="ECTSET02")||offset<1024||offset>4194304||size<1000||size!=f.Length-56-offset||hash.Length!=32)Fail("Файл установщика повреждён. Скачайте его заново.");return new Footer{Offset=offset,Size=size,Hash=hash,Company=magic=="ECTSET02"};}
    static void CopyBytes(Stream input,Stream output,long left,Action<int> progress) {long total=left;byte[] b=new byte[1024*1024];while(left>0){int n=input.Read(b,0,(int)Math.Min(b.Length,left));if(n==0)throw new EndOfStreamException();output.Write(b,0,n);left-=n;if(progress!=null)progress((int)((total-left)*100/total));}}
    static bool ValidOAuth(string path) {try {var j=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(path));var i=(Dictionary<string,object>)j["installed"];return (string)i["project_id"]=="ect-perevody"&&((string)i["client_id"]).EndsWith(".apps.googleusercontent.com",StringComparison.Ordinal)&&!String.IsNullOrEmpty((string)i["client_secret"]);}catch{return false;}}
    static void AppClosed() {if(Process.GetProcessesByName(Path.GetFileNameWithoutExtension(Exe)).Length>0)Fail("Закройте ЕЦТ Переводы, включая значок в трее, и повторите установку.");}
    static void Compat(string target,string report) {
        var pi=new ProcessStartInfo(Path.Combine(target,Exe),"--compat-check \""+report+"\""){WorkingDirectory=target,UseShellExecute=false,CreateNoWindow=true};
        using(var p=Process.Start(pi)){if(!p.WaitForExit(180000)){try{p.Kill();}catch{}Fail("Проверка запуска заняла слишком много времени.");}if(p.ExitCode!=0||!File.Exists(report))Fail("Проверка запуска не пройдена. Подробности: "+report);}
        var j=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(report));if(!j.ContainsKey("ok")||!Object.Equals(j["ok"],true)||!Object.Equals(j["data_root"],Data))Fail("Проверка совместимости не пройдена. Подробности: "+report);
    }
    static void Shortcut(string dir,string target) {if(!Directory.Exists(dir))Directory.CreateDirectory(dir);dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));dynamic s=shell.CreateShortcut(Path.Combine(dir,Name+".lnk"));s.TargetPath=Path.Combine(target,Exe);s.WorkingDirectory=target;s.IconLocation=Path.Combine(target,Exe)+",0";s.Description=Name;s.Save();}
    static void Register(string target,bool desktop) {using(var k=Registry.CurrentUser.CreateSubKey(KeyPrefix+AppKey)){k.SetValue("DisplayName",Name);k.SetValue("DisplayVersion",Version);k.SetValue("Publisher","Oh My God");k.SetValue("DisplayIcon",Path.Combine(target,Exe));k.SetValue("InstallLocation",target);k.SetValue("UninstallString","\""+Path.Combine(target,"Uninstall.exe")+"\" /uninstall");k.SetValue("NoModify",1,RegistryValueKind.DWord);k.SetValue("NoRepair",1,RegistryValueKind.DWord);}Shortcut(Environment.GetFolderPath(Environment.SpecialFolder.Programs),target);string d=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);if(desktop||File.Exists(Path.Combine(d,Name+".lnk")))Shortcut(d,target);}
    static string Install(string input,bool desktop,bool test,Action<string,int> progress) {
        string target=Validate(input,test);AppClosed();string parent=Path.GetDirectoryName(target);Directory.CreateDirectory(parent);
        string id=Guid.NewGuid().ToString("N"),stage=Path.Combine(parent,".ECT-stage-"+id),backup=null,temp=Path.Combine(Path.GetTempPath(),"ECT-"+id+".zip"),report=Path.Combine(Path.GetTempPath(),"ECT-compat-"+id+".json"); bool committed=false;
        Directory.CreateDirectory(stage);
        try {
            Footer foot;
            progress("Проверка встроенного архива…",3);
            using(var f=File.OpenRead(Self)){foot=ReadFooter(f);f.Position=foot.Offset;using(var z=File.Create(temp))CopyBytes(f,z,foot.Size,p=>progress("Подготовка файлов…",3+p/5));f.Position=0;using(var un=File.Create(Path.Combine(stage,"Uninstall.exe")))CopyBytes(f,un,foot.Offset,null);}
            using(var f=File.OpenRead(temp))using(var sha=SHA256.Create())if(!sha.ComputeHash(f).SequenceEqual(foot.Hash))Fail("Контрольная сумма установщика не совпадает. Скачайте файл заново.");
            using(var f=File.OpenRead(temp))using(var z=new ZipArchive(f,ZipArchiveMode.Read)){
                var list=z.Entries.Where(e=>e.FullName==Exe||e.FullName=="README.txt"||e.FullName.StartsWith("_internal/",StringComparison.Ordinal)).ToList();long total=list.Sum(e=>e.Length),done=0;
                string root=stage+"\\";
                foreach(var e in list){string dest=Path.GetFullPath(Path.Combine(stage,e.FullName.Replace('/','\\')));if(!dest.StartsWith(root,CI)||e.FullName.Contains(":"))Fail("Недопустимый путь в архиве.");if(e.FullName.EndsWith("/")){Directory.CreateDirectory(dest);continue;}Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var from=e.Open())using(var to=new FileStream(dest,FileMode.CreateNew,FileAccess.Write))from.CopyTo(to);done+=e.Length;progress("Распаковка всех библиотек…",24+(int)(51*done/Math.Max(1L,total)));}
            }
            if(!IsApp(stage))Fail("В установщике отсутствуют необходимые библиотеки.");
            string oauth=Path.Combine(stage,OAuth),oldOAuth=Path.Combine(target,OAuth);if(foot.Company&&!ValidOAuth(oauth))Fail("В корпоративной сборке отсутствует корректная конфигурация Google.");if(!File.Exists(oauth)&&File.Exists(oldOAuth)){if(!ValidOAuth(oldOAuth))Fail("Старая конфигурация Google некорректна. Сохраните её копию и установите корпоративную версию.");File.Copy(oldOAuth,oauth);}
            progress("Проверка запуска и совместимости…",78);Compat(stage,report);AppClosed();Validate(target,test);
            progress("Установка приложения…",90);if(Directory.Exists(target)){backup=Path.Combine(parent,".ECT-backup-"+id);Directory.Move(target,backup);}try{Directory.Move(stage,target);committed=true;}catch{if(backup!=null&&!Directory.Exists(target))Directory.Move(backup,target);throw;}
            if(!test){try{Register(target,desktop);}catch(Exception e){Note("Registration: "+e);return "Программа установлена. Не удалось создать все ярлыки. Откройте "+Path.Combine(target,Exe);}}
            if(backup!=null)try{Directory.Delete(backup,true);}catch(Exception e){Note("Backup preserved: "+e);}
            progress("Установка завершена",100);return null;
        }finally{try{File.Delete(temp);}catch{}if(!committed){try{Directory.Delete(stage,true);}catch{} } }
    }
    static int RunTest(string target,string report) {try{string warning=Install(target,false,true,(s,p)=>{});File.WriteAllText(report,"OK "+(warning??""));return 0;}catch(Exception e){File.WriteAllText(report,e.ToString());return 1;}}
    static void Uninstall() {
        string target=Path.GetDirectoryName(Self);if(!String.Equals(Self,Path.Combine(target,"Uninstall.exe"),CI)||!IsApp(target))Fail("Не найдена установленная программа.");NoLinks(target);AppClosed();if(MessageBox.Show("Удалить приложение? Записи, заметки и настройки останутся.",Name,MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes)return;
        string internalPath=Path.Combine(target,"_internal");TreeNoLinks(internalPath);Directory.Delete(internalPath,true);File.Delete(Path.Combine(target,Exe));File.Delete(Path.Combine(target,"README.txt"));if(String.Equals(ReadLocation(AppKey),target,CI)){Registry.CurrentUser.DeleteSubKeyTree(KeyPrefix+AppKey,false);foreach(string dir in new[]{Environment.GetFolderPath(Environment.SpecialFolder.Programs),Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory)})File.Delete(Path.Combine(dir,Name+".lnk"));}MessageBox.Show("Программа удалена. Записи и настройки сохранены. Файл Uninstall.exe можно удалить вручную после закрытия окна.",Name);
    }
    static Label LabelAt(Form f,string t,int x,int y,int w,int h){var l=new Label{Text=t,Location=new Point(x,y),Size=new Size(w,h)};f.Controls.Add(l);return l;}
    [STAThread] public static int Main(string[] args) {
        try{
            if(args.Length==3&&args[0]=="--ci-install")return RunTest(args[1],args[2]);
            Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
            if(args.Length==1&&args[0]=="/uninstall"){Uninstall();return 0;}
            if(!Environment.Is64BitOperatingSystem)Fail("Требуется 64-разрядная Windows 10 или 11.");
            Footer footer;using(var fs=File.OpenRead(Self))footer=ReadFooter(fs);
            var f=new Form{Text=Name+" "+Version+" — Setup",ClientSize=new Size(600,310),StartPosition=FormStartPosition.CenterScreen,FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,MinimizeBox=false,Font=new Font("Segoe UI",10),BackColor=Color.FromArgb(15,24,39),ForeColor=Color.White};try{f.Icon=Icon.ExtractAssociatedIcon(Self);}catch{}
            var title=LabelAt(f,Name+" · "+Version,22,18,555,34);title.Font=new Font("Segoe UI",19,FontStyle.Bold);title.ForeColor=Color.FromArgb(78,211,221);
            LabelAt(f,footer.Company?"Полная сборка · Google OAuth встроен":"Полная сборка · все необходимые библиотеки",24,58,555,28);
            LabelAt(f,"Папка установки:",24,95,555,22);
            var path=new TextBox{Location=new Point(24,120),Size=new Size(440,28),Text=ReadLocation(AppKey)??Path.Combine(Local,"Programs",Folder)};f.Controls.Add(path);
            var browse=new Button{Text="Обзор…",Location=new Point(475,118),Size=new Size(100,30)};f.Controls.Add(browse);browse.Click+=(s,e)=>{using(var b=new FolderBrowserDialog{Description="Выберите отдельную папку для установки",SelectedPath=Directory.Exists(path.Text)?path.Text:"",ShowNewFolderButton=true})if(b.ShowDialog()==DialogResult.OK)path.Text=b.SelectedPath;};
            var desktop=new CheckBox{Text="Создать ярлык на рабочем столе",Checked=true,Location=new Point(24,156),Size=new Size(540,26)};f.Controls.Add(desktop);var launch=new CheckBox{Text="Запустить программу после установки",Checked=true,Location=new Point(24,185),Size=new Size(540,26)};f.Controls.Add(launch);
            var bar=new ProgressBar{Location=new Point(24,221),Size=new Size(551,16)};f.Controls.Add(bar);var status=LabelAt(f,"Готово к установке",24,242,550,25);
            var install=new Button{Text="Установить",Location=new Point(337,270),Size=new Size(115,32)};var cancel=new Button{Text="Отмена",Location=new Point(460,270),Size=new Size(115,32)};f.Controls.Add(install);f.Controls.Add(cancel);f.AcceptButton=install;f.CancelButton=cancel;
            foreach(var b in new[]{browse,install,cancel}){b.FlatStyle=FlatStyle.Flat;b.BackColor=Color.FromArgb(32,62,81);b.ForeColor=Color.White;}
            bool busy=false,done=false;int result=0,last=-1;var timer=Stopwatch.StartNew();f.FormClosing+=(s,e)=>{if(busy)e.Cancel=true;};cancel.Click+=(s,e)=>{if(!busy)f.Close();};install.Click+=(s,e)=>{if(done){f.Close();return;}if(busy)return;busy=true;install.Enabled=cancel.Enabled=browse.Enabled=path.Enabled=desktop.Enabled=launch.Enabled=false;try{string warning=Install(path.Text,desktop.Checked,false,(msg,p)=>{if(p!=last||timer.ElapsedMilliseconds>250){bar.Value=p;status.Text=msg;last=p;timer.Restart();Application.DoEvents();}});done=true;result=0;status.Text="Установка завершена.";install.Text="Готово";if(warning!=null)MessageBox.Show(warning,Name);if(launch.Checked)try{Process.Start(new ProcessStartInfo(Path.Combine(Normalize(path.Text),Exe)){WorkingDirectory=Normalize(path.Text),UseShellExecute=true});}catch(Exception ex){Note(ex.ToString());MessageBox.Show("Установлено, но не удалось запустить приложение: "+ex.Message,Name);}}catch(Exception ex){result=1;Note(ex.ToString());status.Text="Не удалось установить программу.";MessageBox.Show(ex.Message+"\n\nЖурнал: "+Log,Name+" — Setup",MessageBoxButtons.OK,MessageBoxIcon.Error);}finally{busy=false;install.Enabled=cancel.Enabled=true;if(!done)browse.Enabled=path.Enabled=desktop.Enabled=launch.Enabled=true;}};
            Application.Run(f);return result;
        }catch(Exception e){Note(e.ToString());MessageBox.Show(e.Message+"\n\nЖурнал: "+Log,Name+" — Setup",MessageBoxButtons.OK,MessageBoxIcon.Error);return 1;}
    }
}
