using System;
using System.Drawing;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using System.Web.Script.Serialization;
using System.Threading;
using System.Text;

public class Row {
    public string name,tag,fav,ally,enemy,side;
    public bool hasTag;
}
public class PanelData {
    public string title,subtitle;
    public bool english;
    public Row[] rows;
    public int seconds;
}

public class BriefData {
    public string kind;
    public bool enabled;
    public ScoreData panel;
    public string map,clock,notice;
    public int seconds,age;
    public bool sample,english,blueRight;
    public int?[] frame;
    public int[] levels,alive;
}

// Share window behavior without moving focus away from the game.
abstract class GameWindow:Form {
    protected GameWindow(){
        FormBorderStyle=FormBorderStyle.None; ShowInTaskbar=false; StartPosition=FormStartPosition.Manual;
        AutoScaleMode=AutoScaleMode.None; DoubleBuffered=true; TopMost=true;
    }
    protected override bool ShowWithoutActivation { get {return true;} }
    protected override CreateParams CreateParams {
        get {var cp=base.CreateParams;cp.ExStyle|=0x08000080;return cp;}
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x21){m.Result=new IntPtr(3);return;}
        base.WndProc(ref m);
    }
}

class BriefWindow:GameWindow {
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr w,int id,uint mod,uint key);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr w,int id);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,uint flags);
    const string Blue="#76c5ff",Red="#ff919e",Ink="#101b30",White="#f4f7ff",Soft="#b5c4db";
    const int W=440,H=167;
    readonly System.Windows.Forms.Timer timer=new System.Windows.Forms.Timer();
    readonly System.Diagnostics.Stopwatch elapsed=new System.Diagnostics.Stopwatch();
    readonly System.IO.TextWriter output;
    readonly System.Windows.Forms.Timer hudRetry=new System.Windows.Forms.Timer { Interval=3000 };
    BriefData data;
    float scale;
    int duration;
    static readonly string[] factors={"Level","Structures","Lanes","Resources","Objective"};
    static readonly string[] dimensions={"等级","建筑","兵线","资源","机制"};
    ScoreWindow scoreboard;
    bool registered,hudRegistered;
    protected override CreateParams CreateParams {
        get {
            var cp=base.CreateParams;
            cp.ExStyle |= 0x80020; // LAYERED | TRANSPARENT
            return cp;
        }
    }
    public BriefWindow(System.IO.TextWriter writer){
        output=writer;
        hudRetry.Tick+=delegate { RegisterHudKey(); };
        Text="风暴小本本 · 局势简报";
        BackColor=ColorTranslator.FromHtml(Ink); Opacity=0.97;
        timer.Interval=50;
        timer.Tick+=(o,e)=>{
            if(elapsed.ElapsedMilliseconds>=duration){timer.Stop();Hide();}
            else Invalidate();
        };
    }
    protected override void Dispose(bool disposing){
        if(disposing){
            timer.Dispose();
            hudRetry.Dispose();
            if(scoreboard!=null)scoreboard.Dispose();
        }
        base.Dispose(disposing);
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x0312){
            if(m.WParam.ToInt32()==2 && registered)output.WriteLine("show");
            if(m.WParam.ToInt32()==3 && hudRegistered)output.WriteLine("hud toggle");
            return;
        }
        if(m.Msg==0x84){m.Result=new IntPtr(-1);return;}
        base.WndProc(ref m);
    }
    int S(float n){return (int)Math.Round(n*scale);}
    public void Present(BriefData packet,bool renderOnly){
        data=packet;
        Text=data.english?"Storm Notebook · Match Brief":"风暴小本本 · 局势简报";
        var bounds=Screen.FromHandle(GetForegroundWindow()).Bounds;
        scale=renderOnly?1f:Math.Min((bounds.Width-12f)/W,Math.Max(0.9f,bounds.Height/1080f));
        int height=String.IsNullOrEmpty(data.notice)?H:83;
        int x=bounds.Left+(bounds.Width-S(W))/2,y=bounds.Top+(int)(bounds.Height*.104);
        SetBounds(x,y,S(W),S(height));
        duration=1000*Math.Max(1,Math.Min(10,data.seconds));
        timer.Stop();elapsed.Restart();
        if(renderOnly)return;
        Show();
        SetWindowPos(Handle,new IntPtr(-1),x,y,S(W),S(height),0x0050);
        Invalidate();timer.Start();
    }
    void box(Graphics g,float x,float y,float w,float h,string color){
        using(var b=new SolidBrush(ColorTranslator.FromHtml(color)))
            g.FillRectangle(b,S(x),S(y),S(x+w)-S(x),S(y+h)-S(y));
    }
    void text(Graphics g,int x,int y,int w,int h,string str,string color,float size,bool bold=false,int align=0){
        var flags=TextFormatFlags.SingleLine|TextFormatFlags.NoPadding|TextFormatFlags.NoPrefix|
                  TextFormatFlags.EndEllipsis|TextFormatFlags.VerticalCenter;
        if(align==1)flags|=TextFormatFlags.HorizontalCenter;
        if(align==2)flags|=TextFormatFlags.Right;
        using(var font=new Font("Microsoft YaHei UI",size*scale,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
            TextRenderer.DrawText(g,str,font,new Rectangle(S(x),S(y),S(w),S(h)),ColorTranslator.FromHtml(color),flags);
    }
    protected override void OnPaint(PaintEventArgs e){
        if(data==null)return;
        var g=e.Graphics;
        bool has=data.frame!=null;
        int height=has?H:83;
        box(g,0,0,W,33,"#1a2943");
        box(g,0,0,4,33,data.sample?"#ffd279":"#65e3c2");
        bool en=data.english;
        string map=String.IsNullOrEmpty(data.map)?(en?"Match brief":"局势简报"):data.map;
        text(g,14,0,en?214:182,33,(data.sample&&!en?"示例  ·  ":"")+map,White,en?13:15,true);
        if(has){
            var v=data.frame;
            int age=data.age+(int)elapsed.Elapsed.TotalSeconds;
            text(g,en?215:175,0,90,33,data.clock,White,16,true,1);
            text(g,271,0,155,33,en?(data.sample?"Preview":age==0?"Just updated":age+"s ago"):data.sample?"简报预览":(age==0?"刚刚更新":age+" 秒前更新"),age>=30?"#ffd279":Soft,13,false,2);
            int score=v[0]??0;
            string headline=en?(score==0?"Even":(score>0?"Blue +":"Red +")+Math.Abs(score)):score==0?"双方均势":(score>0?"蓝方":"红方")+"领先 "+Math.Abs(score)+" 分";
            text(g,125,37,190,38,headline,score==0?White:score>0?Blue:Red,21,true,1);
            int left=76+Math.Max(-75,Math.Min(75,(int)((data.blueRight?-score:score)*.76)));
            box(g,144,81,left,4,data.blueRight?Red:Blue);
            box(g,144+left,81,152-left,4,data.blueRight?Blue:Red);
            box(g,219,78,2,10,White);
            for(int i=0;i<2;i++){
                int side=data.blueRight?1-i:i;
                int x=side==0?14:300, align=side*2;
                string caption=en?(i==0?"Blue  Lv. ":"Red  Lv. ")+data.levels[i]:(i==0?"蓝方  ":"红方  ")+data.levels[i]+" 级";
                text(g,x,38,126,29,caption,i==0?Blue:Red,18,true,align);
                string threat=v[8+i].HasValue?v[8+i].Value+"%":"—";
                text(g,x,68,126,25,en?data.alive[i]+" alive  Threat "+threat:"存活 "+data.alive[i]+"   威胁 "+threat,Soft,en?12:13,false,align);
            }
            for(int i=0;i<5;i++){
                int x=10+i*85;int n=v[i+1]??0;
                box(g,x,102,80,53,n>0?"#163451":n<0?"#41253a":"#202e45");
                text(g,x,104,80,21,en?factors[i]:dimensions[i],Soft,12,false,1);
                string value=en?(n==0?"Even":(n>0?"Blue +":"Red +")+Math.Abs(n)):n==0?"持平":(n>0?"蓝 +":"红 +")+Math.Abs(n);
                text(g,x,123,80,29,value,n>0?Blue:n<0?Red:White,15,true,1);
            }
        }else{
            text(g,14,33,W-28,46,data.notice,White,en?14:16,true,1);
        }
        float remaining=Math.Max(0f,1f-(float)elapsed.Elapsed.TotalMilliseconds/duration);
        box(g,0,height-3,W*remaining,3,"#6ce0c5");
    }
    void Hotkey(bool enabled){
        if(!enabled){
            if(registered)UnregisterHotKey(Handle,2);
            registered=false;timer.Stop();Hide();return;
        }
        registered=registered||RegisterHotKey(Handle,2,0x4002,(uint)Keys.F8);
        output.WriteLine(registered?"ready":"conflict");
    }
    void RegisterHudKey(){
        hudRegistered=RegisterHotKey(Handle,3,0x4002,(uint)Keys.F7);
        if(hudRegistered || !hudRetry.Enabled)output.WriteLine(hudRegistered?"hud ready":"hud conflict");
        hudRetry.Enabled=!hudRegistered;
    }
    void Dispatch(BriefData packet){
        if(packet.kind=="hotkey"){Hotkey(packet.enabled);return;}
        if(packet.kind=="hud"){
            // Keep Ctrl+F7 registered while hidden, and release it at match end.
            if(packet.enabled){
                if(!hudRegistered && !hudRetry.Enabled)RegisterHudKey();
            }else if(hudRegistered || hudRetry.Enabled){
                hudRetry.Stop();
                if(hudRegistered)UnregisterHotKey(Handle,3);
                hudRegistered=false;
                if(data!=null && !data.sample && data.frame!=null){timer.Stop();Hide();}
            }
            if(packet.panel==null){
                if(scoreboard!=null){scoreboard.Dispose();scoreboard=null;}
                return;
            }
            if(scoreboard==null){
                scoreboard=new ScoreWindow(output);
                // A monitor may have been disconnected while the HUD was hidden.
                output.WriteLine("hud display");
            }
            scoreboard.Present(packet.panel);
        }else if(registered)Present(packet,false);
    }
    public static void Run(string[] args,System.IO.StreamReader input){
        var json=new JavaScriptSerializer();
        using(var output=new System.IO.StreamWriter(Console.OpenStandardOutput(),new UTF8Encoding(false)))
        using(var win=new BriefWindow(output)){
            if(args[0]=="--brief-image"){
                win.Present(json.Deserialize<BriefData>(input.ReadLine()),true);
                using(var image=new Bitmap(win.Width,win.Height)){
                    win.DrawToBitmap(image,win.ClientRectangle);
                    image.Save(args[1],System.Drawing.Imaging.ImageFormat.Png);
                }
                return;
            }
            output.AutoFlush=true;
            if(args[1]!="8"&&args[1]!="0")return;
            IntPtr hwnd=win.Handle;
            win.Hotkey(args[1]=="8");
            try{
                var thread=new Thread(()=>{
                    try{
                        string line;
                        while((line=input.ReadLine())!=null){
                            var packet=json.Deserialize<BriefData>(line);
                            win.BeginInvoke((Action)(()=>win.Dispatch(packet)));
                        }
                    }catch(System.IO.IOException){}
                    finally{win.BeginInvoke((Action)Application.ExitThread);}
                });
                thread.IsBackground=true;thread.Start();
                Application.Run();
            }finally{
                if(win.hudRegistered)UnregisterHotKey(hwnd,3);
                if(win.registered)UnregisterHotKey(hwnd,2);
            }
        }
    }
}

class Overlay:GameWindow {
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr w,int id,uint mod,uint key);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr w,int id);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,uint flags);
    PanelData d;
    float scale;
    int height;
    bool hot;
    System.Windows.Forms.Timer timer=new System.Windows.Forms.Timer();
    const int width=722;
    const string white="#f1f4ff",soft="#b5c3dd",mint="#78ecd0",red="#ff9bac";
    public Overlay(PanelData data){
        d=data; height=110+48*d.rows.Length;
        var bounds=Screen.FromHandle(GetForegroundWindow()).WorkingArea;
        scale=Math.Min(Math.Min((bounds.Width-20f)/width,(bounds.Height-20f)/height),Math.Max(1f,bounds.Height/1060f));
        Size=new Size(S(width),S(height));Location=new Point(bounds.Right-Width-10,bounds.Top+10);
        Text=d.english?"Storm Notebook · Roster Overlay":"风暴小本本 · 对局浮窗";
        timer.Interval=Math.Max(1,d.seconds)*1000;
        timer.Tick+=(o,e)=>{Hide();timer.Stop();};
    }
    void Reveal(){
        Show();SetWindowPos(Handle,new IntPtr(-1),0,0,0,0,0x0053);
        timer.Stop();if(d.seconds>0)timer.Start();
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x0312){if(Visible)Hide();else Reveal();return;}
        base.WndProc(ref m);
        if(m.Msg==0x84){
            var p=PointToClient(Cursor.Position);
            if(p.Y<S(52)&&p.X<S(width-50))m.Result=new IntPtr(2);
        }
    }
    protected override void OnMouseDown(MouseEventArgs e){if(e.X>S(width-50)&&e.Y<S(52))Hide();}
    int S(int n){return (int)Math.Round(n*scale);}
    void box(Graphics g,int x,int y,int w,int h,string color){
        using(var b=new SolidBrush(ColorTranslator.FromHtml(color)))g.FillRectangle(b,S(x),S(y),S(x+w)-S(x),S(y+h)-S(y));
    }
    void label(Graphics g,int x,int y,int w,int h,string value,string color,float size,bool bold=false){
        using(var f=new Font("Microsoft YaHei UI",size*scale,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
            TextRenderer.DrawText(g,value,f,new Rectangle(S(x),S(y),S(w),S(h)),ColorTranslator.FromHtml(color),
               TextFormatFlags.SingleLine|TextFormatFlags.EndEllipsis|TextFormatFlags.NoPrefix|TextFormatFlags.VerticalCenter|TextFormatFlags.NoPadding);
    }
    protected override void OnPaint(PaintEventArgs e){
        var g=e.Graphics;
        box(g,0,0,width,height,"#141c34");
        label(g,14,3,648,26,d.title,white,16,true);
        label(g,14,29,650,22,d.subtitle,soft,12);
        label(g,686,3,28,43,"×",white,23);
        box(g,0,54,width,26,"#344063");
        label(g,14,54,253,26,d.english?"Side     Player / Tags":"阵营     玩家 / 标签",white,13);
        label(g,273,54,196,26,d.english?"Top heroes · Games":"常用英雄 · 出场数",white,13);
        label(g,478,54,117,26,d.english?"My WR with":"同队 · 我的胜率",mint,13);
        label(g,601,54,119,26,d.english?"My WR vs.":"对阵 · 我的胜率",red,13);
        int y=80;
        foreach(var r in d.rows){
            bool ally=r.side=="队友";
            string color=ally?mint:red;
            box(g,0,y,width,47,ally?"#193243":"#332439");
            box(g,0,y,3,47,color);
            label(g,12,y,38,47,d.english?(ally?"Ally":"Foe"):r.side,color,13,true);
            label(g,54,y+1,209,23,r.name,white,14,true);
            label(g,54,y+24,209,21,r.tag,!r.hasTag?soft:"#ffda88",13);
            string[] fav=r.fav.Split('\n');
            label(g,273,y+1,197,23,fav[0],white,13);
            if(fav.Length>1)label(g,273,y+24,197,21,fav[1],soft,13);
            label(g,478,y,120,47,d.english?r.ally.Replace(" games","").Replace(" game",""):r.ally,ally?mint:soft,13,ally);
            label(g,601,y,117,47,d.english?r.enemy.Replace(" games","").Replace(" game",""):r.enemy,ally?soft:red,13,!ally);
            y+=48;
        }
        label(g,14,y,width-20,30,d.english?
            (hot?"Alt + Shift + H to toggle":"Show again in Storm Notebook")+"   ·   Drag title to move   ·   "+
            (d.seconds==0?"Manual hide":"Hides in "+d.seconds+"s")+"   ·   * Win rate uses decided games only":
            (hot?"Alt + Shift + H 显示 / 隐藏":"在小本本中可重新显示")+
            "     拖动标题移动     "+(d.seconds==0?"手动隐藏":d.seconds+" 秒后隐藏")+"     * 场次含胜负未知，胜率仅计已结算",soft,12);
    }
    [STAThread] static void Main(string[] args){
        SetProcessDPIAware();
        using(var input=new System.IO.StreamReader(Console.OpenStandardInput(),Encoding.UTF8)){
            if(args.Length==2 && args[0]=="--hud-image"){
                var data=new JavaScriptSerializer().Deserialize<ScoreData>(input.ReadLine());
                using(var image=ScoreBoard.Render(data))
                    image.Save(args[1],args[1].EndsWith(".bmp",StringComparison.OrdinalIgnoreCase)
                        ?System.Drawing.Imaging.ImageFormat.Bmp:System.Drawing.Imaging.ImageFormat.Png);
                return;
            }
            if(args.Length==2 && (args[0]=="--brief"||args[0]=="--brief-image")){
                if(args[0]=="--brief")ScoreWindow.UseMonitorDpi();
                BriefWindow.Run(args,input);return;
            }
            var d=new JavaScriptSerializer().Deserialize<PanelData>(input.ReadLine());
            using(var win=new Overlay(d)){
                if(args.Length==1){
                    using(var img=new Bitmap(win.Width,win.Height)){win.DrawToBitmap(img,win.ClientRectangle);img.Save(args[0],System.Drawing.Imaging.ImageFormat.Png);}
                    return;
                }
                win.hot=RegisterHotKey(win.Handle,1,0x4005,0x48);
                win.Reveal();
                var t=new Thread(()=>{
                    while(input.ReadLine()=="show")win.BeginInvoke((Action)win.Reveal);
                    win.BeginInvoke((Action)(()=>{UnregisterHotKey(win.Handle,1);Application.ExitThread();}));
                });
                t.IsBackground=true;t.Start();
                Application.Run();
            }
        }
    }
}
