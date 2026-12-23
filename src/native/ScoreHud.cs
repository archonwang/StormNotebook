using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Windows.Forms;

public class ScoreData {
    public int width, opacity, x, y;
    public bool edit, sample, english, blueRight;
    public string notice;
    public string[] labels;
    public int?[] frame;

    public bool SameBoard(ScoreData other){
        return other!=null && width==other.width && blueRight==other.blueRight &&
            english==other.english && sample==other.sample && notice==other.notice &&
            (frame==null ? other.frame==null : other.frame!=null && frame.SequenceEqual(other.frame));
    }
}

sealed class ScoreWindow:GameWindow {
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr hwnd,int index);
    [DllImport("user32.dll")] static extern int SetWindowLong(IntPtr hwnd,int index,int value);
    [DllImport("user32.dll")] static extern bool SetLayeredWindowAttributes(IntPtr hwnd,uint key,byte alpha,uint flags);
    const int Layered=0x80000, Transparent=0x20;
    readonly TextWriter output;
    readonly Timer movement = new Timer { Interval=65 };
    readonly System.Diagnostics.Stopwatch elapsed=new System.Diagnostics.Stopwatch();
    Bitmap board;
    ScoreData data;
    Point anchor;
    bool dragging, editable;

    public static void UseMonitorDpi(){
        try { SetThreadDpiAwarenessContext(new IntPtr(-4)); }
        catch(EntryPointNotFoundException){} // Older Windows 10 uses the process DPI.
    }
    public ScoreWindow(TextWriter writer){
        output=writer;
        Text="Storm Notebook · Advantage";
        BackColor=Color.FromArgb(13,20,32);
        movement.Tick+=delegate {
            // Animate only the threat strip for a short burst after a new score.
            if(elapsed.ElapsedMilliseconds>=1200)movement.Stop();
            Invalidate(new Rectangle(0,Height*5/6,Width,Height-Height*5/6));
        };
    }
    protected override CreateParams CreateParams {
        get {var cp=base.CreateParams;cp.ExStyle|=Layered|(editable?0:Transparent);return cp;}
    }
    protected override void Dispose(bool disposing){
        if(disposing){
            movement.Dispose();
            if(board!=null)board.Dispose();
        }
        base.Dispose(disposing);
    }
    void SetEditing(bool edit,int opacity){
        editable=edit;
        if(!edit){dragging=false;Capture=false;}
        Cursor=edit?Cursors.SizeAll:Cursors.Default;
        int style=GetWindowLong(Handle,-20)|Layered;
        SetWindowLong(Handle,-20,edit?style&~Transparent:style|Transparent);
        SetLayeredWindowAttributes(Handle,0,(byte)Math.Round(255.0*opacity/100),2);
    }
    public void Present(ScoreData next){
        if(next.width<220||next.width>704||next.opacity<10||next.opacity>100)return;
        if(next.labels==null||next.labels.Length!=10||(next.frame!=null&&next.frame.Length!=10))return;
        bool repaint=!next.SameBoard(data);
        bool animate=next.frame!=null && !next.edit && !next.sample &&
            (data==null||data.frame==null||!next.frame.SequenceEqual(data.frame)) &&
            (next.frame[8]>10||next.frame[9]>10);
        if(data==null||editable!=next.edit||data.opacity!=next.opacity)
            SetEditing(next.edit,next.opacity);
        if(repaint){
            var fresh=ScoreBoard.Render(next,false);
            if(board!=null)board.Dispose();
            board=fresh;
            movement.Stop();
            if(animate){elapsed.Restart();movement.Start();}
        }
        data=next;
        if(!dragging)SetBounds(data.x,data.y,board.Width,board.Height);
        if(!Visible)Show();
        if(repaint)Invalidate();
    }
    protected override void OnPaint(PaintEventArgs e){
        if(board==null)return;
        e.Graphics.DrawImageUnscaled(board,0,0);
        ScoreBoard.DrawThreat(e.Graphics,data,movement.Enabled?elapsed.Elapsed.TotalSeconds:0);
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x84&&!editable){m.Result=new IntPtr(-1);return;}
        base.WndProc(ref m);
        if(m.Msg==0x7e&&data!=null)output.WriteLine("hud display");
    }
    protected override void OnMouseDown(MouseEventArgs e){
        if(!editable)return;
        if(e.Button==MouseButtons.Right){
            SetEditing(false,data.opacity);
            output.WriteLine("hud lock");
        }else if(e.Button==MouseButtons.Left){
            anchor=e.Location;dragging=true;Capture=true;
        }
    }
    protected override void OnMouseMove(MouseEventArgs e){
        if(!dragging)return;
        Point p=Cursor.Position;
        int x=p.X-anchor.X, y=p.Y-anchor.Y;
        long best=long.MaxValue;
        Point dest=Location;
        foreach(Screen screen in Screen.AllScreens){
            var r=screen.Bounds;
            int left=Math.Max(r.Left,Math.Min(x,r.Right-Width));
            int top=Math.Max(r.Top,Math.Min(y,r.Bottom-Height));
            long dx=left-x,dy=top-y,dist=dx*dx+dy*dy;
            if(dist<best){best=dist;dest=new Point(left,top);}
        }
        if(Location!=dest)Location=dest;
    }
    protected override void OnMouseUp(MouseEventArgs e){
        if(!dragging||e.Button!=MouseButtons.Left)return;
        OnMouseMove(e);
        dragging=false;Capture=false;
        output.WriteLine("hud move "+Left+" "+Top);
    }
    protected override void OnMouseCaptureChanged(EventArgs e){
        if(!Capture)dragging=false;
        base.OnMouseCaptureChanged(e);
    }
}

// The same 352 x 240 coordinate space and blue/red score order as widget.js.
static class ScoreBoard {
    static Color Hex(int rgb){return Color.FromArgb(unchecked((int)0xff000000)|rgb);}
    static readonly Color Blue=Hex(0x55c7ff),Red=Hex(0xff727b),White=Hex(0xe7eef9),
        Rail=Hex(0x2b3546),Muted=Hex(0x718098);
    static float At(bool right,float x){return right?352-x:x;}
    static void Bar(Graphics g,float x,float y,float w,float h,Color color){
        if(w<=0)return;
        float r=Math.Min(1.3f,Math.Min(w,h)/2);
        using(var b=new SolidBrush(color))
        using(var path=new GraphicsPath()){
            float d=r*2;
            path.AddArc(x,y,d,d,180,90);
            path.AddArc(x+w-d,y,d,d,270,90);
            path.AddArc(x+w-d,y+h-d,d,d,0,90);
            path.AddArc(x,y+h-d,d,d,90,90);
            path.CloseFigure();
            g.FillPath(b,path);
        }
    }
    static void Segment(Graphics g,bool right,float x,float y,float length,Color c){
        Bar(g,At(right,right?x+length:x),y,length,5,c);
    }
    // Use the SVG baseline and scale vector outlines, including at fractional HUD sizes.
    static void Text(Graphics g,float x,float baseline,string value,float size,Color c,bool number=false,bool bold=true){
        FontStyle style=bold?FontStyle.Bold:FontStyle.Regular;
        using(var font=new Font(number?"Bahnschrift":"Microsoft YaHei UI",size,style,GraphicsUnit.Pixel))
        using(var family=font.FontFamily)
        using(var brush=new SolidBrush(c))
        using(var path=new GraphicsPath(FillMode.Winding))
        using(var format=new StringFormat(StringFormat.GenericTypographic)){
            format.Alignment=StringAlignment.Center;
            float ascent=size*family.GetCellAscent(style)/family.GetEmHeight(style);
            path.AddString(value,family,(int)style,size,new PointF(x,baseline-ascent),format);
            g.FillPath(brush,path);
        }
    }
    static void Emblem(Graphics g){
        var saved=g.Save();
        g.TranslateTransform(140,14.5f);g.ScaleTransform(.68f,.68f);
        using(var blade=new GraphicsPath())
        using(var b=new SolidBrush(Hex(0xe5edf9)))
        using(var shine=new SolidBrush(Hex(0x87b3e4))){
            blade.AddBezier(-5,-14.4f,3.4f,-17.1f,13.9f,-10.9f,15.1f,-3);
            blade.AddBezier(15.1f,-3,11.3f,-8.9f,1.2f,-11.4f,-5,-5.8f);
            for(int i=0;i<3;i++){
                g.FillPath(b,blade);
                g.FillPolygon(shine,new[]{new PointF(-5,-14.4f),new PointF(-5,-5.8f),new PointF(-2.2f,-9.8f)});
                g.RotateTransform(120);
            }
        }
        g.Restore(saved);
    }
    static void Lead(Graphics g,int score,bool flip){
        bool right=(score<0)!=flip;
        int n=Math.Abs(score),count=(n+19)/20;
        Color team=score>0?Blue:score<0?Red:White;
        Text(g,176,49,n.ToString(),31,team,true);
        float edge=n==100?144:n>9?151:158;
        for(int i=0;i<count;i++){
            var saved=g.Save();
            g.TranslateTransform(At(right,edge-i*10),38);
            if(right)g.ScaleTransform(-1,1);
            using(var b=new SolidBrush(Color.FromArgb((int)(255*(1-(count-i-1)*.135)),team)))
                g.FillPolygon(b,new[]{new PointF(4.5f,-9),new PointF(-.9f,-9),new PointF(-7.5f,0),
                    new PointF(-.9f,9),new PointF(4.5f,9),new PointF(-2,0)});
            g.Restore(saved);
        }
        float w=n*1.64f;
        Bar(g,12,55,328,6,Rail);
        Bar(g,right?176:176-w,55,w,6,team);
        g.FillRectangle(Brushes.White,175,53,2,10);
    }
    static void Finish(Graphics g,bool right,Color team,int? effort,int? threat){
        Text(g,At(right,26),192,effort.HasValue?effort.ToString():"–",effort==100?19:21,
            effort.HasValue?team:Muted,true);
        Text(g,At(right,26),229,threat.HasValue?threat.ToString():"–",threat==100?22:25,
            threat.HasValue?team:Muted,true);
        Segment(g,right,70,182.5f,62,Rail);
        Segment(g,right,70,182.5f,(effort??0)*.62f,team);
        float mid=At(right,101);
        g.DrawLine(Pens.White,mid,181,mid,189);
        Segment(g,right,51,224,78,Rail);
        if(!effort.HasValue)return;
        int grade=effort>=65?2:effort>=56?1:effort>=45?0:effort>=36?-1:-2;
        var saved=g.Save();
        g.TranslateTransform(At(right,54),185);
        g.RotateTransform(-45*grade);
        using(var p=new Pen(grade==0?Hex(0x9ba9ba):team,2.25f)){
            p.StartCap=p.EndCap=LineCap.Round;p.LineJoin=LineJoin.Round;
            g.DrawLine(p,-6,0,6,0);
            g.DrawLines(p,new[]{new Point(1,-5),new Point(6,0),new Point(1,5)});
        }
        g.Restore(saved);
    }
    static void Prepare(Graphics g,int width){
        g.SmoothingMode=SmoothingMode.AntiAlias;
        g.ScaleTransform(width/352f,width/352f);
    }
    public static Bitmap Render(ScoreData d,bool withThreat=true){
        var bmp=new Bitmap(d.width,(int)Math.Round(d.width*240.0/352));
        using(var g=Graphics.FromImage(bmp)){
            Prepare(g,d.width);
            g.Clear(Hex(0x0d1420));
            if(d.frame==null){
                Text(g,176,125,d.notice,d.english?12:15,White);
                return bmp;
            }
            using(var b=new SolidBrush(Hex(0x111c2c)))g.FillRectangle(b,0,0,352,64);
            Emblem(g);
            Text(g,188.5f,19.5f,d.labels[0],d.english?12:14,White);
            Text(g,d.blueRight?323:30,36,d.labels[1],16,Blue);
            Text(g,d.blueRight?30:323,36,d.labels[2],16,Red);
            if(!string.IsNullOrEmpty(d.notice))
                Text(g,317,12,d.notice,10,Hex(0xffde9e));
            Lead(g,d.frame[0]??0,d.blueRight);
            for(int k=0;k<5;k++){
                int y=77+k*20,v=d.frame[k+1]??0;
                float len=Math.Abs(v)*1.09f;
                bool right=(v<0)!=d.blueRight;
                Color team=v>0?Blue:Red;
                Text(g,176.5f,y+4.7f,d.labels[3+k],d.english?11:13,White,false,d.english);
                Bar(g,42,y-2.5f,109,5,Rail);Bar(g,201,y-2.5f,109,5,Rail);
                if(v==0)continue;
                Segment(g,right,151-len,y-2.5f,len,team);
                Text(g,At(right,25),y+5.2f,Math.Abs(v).ToString(),16,team,true);
            }
            using(var pen=new Pen(Hex(0x2b3646))){
                g.DrawLine(pen,12,168.5f,340,168.5f);
                g.DrawLine(pen,12,201.5f,340,201.5f);
            }
            Text(g,176.5f,190,d.labels[8],d.english?12:14,White);
            Text(g,176.5f,226,d.labels[9],d.english?12:14,White);
            Finish(g,d.blueRight,Blue,d.frame[6],d.frame[8]);
            Finish(g,!d.blueRight,Red,d.frame[7],d.frame[9]);
            if(withThreat){
                g.ResetTransform();
                DrawThreat(g,d,0);
            }
        }
        return bmp;
    }
    public static void DrawThreat(Graphics g,ScoreData data,double seconds){
        if(data.frame==null)return;
        var state=g.Save();
        Prepare(g,data.width);
        g.SetClip(new RectangleF(0,200,352,40),CombineMode.Intersect);
        for(int side=0;side<2;side++){
            int value=data.frame[8+side]??0;
            if(value<=0)continue;
            var saved=g.Save();
            bool right=(side==1)!=data.blueRight;
            g.TranslateTransform(At(right,51),224);
            if(right)g.ScaleTransform(-1,1);
            Fire(g,side,value,seconds);
            g.Restore(saved);
        }
        g.Restore(state);
    }
    // Port of widget.js fire(): two layers of curled flame and rising sparks.
    static void Fire(Graphics g,int side,int value,double seconds){
        float width=value*.78f,heat=Math.Max(0,(value-10)/90f),height=2+18*heat;
        Color team=side==0?Blue:Red,glow=Hex(side==0?0x188bff:0xff4220),
            edge=Hex(side==0?0x33d9ff:0xff8637),light=Hex(side==0?0xc3f9ff:0xffdf85);
        using(var bar=new LinearGradientBrush(new PointF(0,0),new PointF(width,0),team,heat>.45?light:team)){
            g.FillRectangle(bar,0,0,width,5);
            if(heat<=0)return;
            double t=seconds*(2.1+heat*2.25)+side*4.24;
            using(var p=new GraphicsPath()){
                p.AddEllipse(-10,-height-2,width+20,2*height+6);
                using(var halo=new PathGradientBrush(p)){
                    halo.CenterColor=Color.FromArgb((int)(164*heat),glow);
                    halo.SurroundColors=new[]{Color.FromArgb(0,glow)};
                    g.FillPath(halo,p);
                }
            }
            int count=(int)Math.Ceiling(width/4.75);
            for(int layer=0;layer<2;layer++){
                bool inner=layer==1;
                int alpha=(int)(255*heat*(inner ? .85 : 1));
                using(var flame=new LinearGradientBrush(new PointF(0,1),new PointF(0,-height*(inner ? .6f : 1)),
                      Color.FromArgb(alpha,inner?light:edge),Color.FromArgb(alpha,inner?edge:glow)))
                using(var path=new GraphicsPath()){
                    flame.WrapMode=WrapMode.TileFlipY;
                    for(int i=0;i<count;i++){
                        float k=(i+.5f)/count,x=k*width;
                        double phi=i*8.76+layer*1.5+t*(1+.21*Math.Sin(1.71*i));
                        float r=(float)((1.3+2.9*heat)*(.90+.25*Math.Cos(phi))*(inner ? .72 : 1));
                        float h=(float)(height*(inner ? .46 : 1)*(.66+.25*Math.Sin(phi)+.15*Math.Cos(1.33*phi+2))*(.54+.54*k));
                        float curl=(float)((.7+Math.Sin(phi*.78)*2.5)*heat);
                        path.Reset();
                        path.AddBezier(x-r,1,x-r,-h*.42f,x+curl,-h*.37f,x+curl*.5f-1,-h);
                        path.AddBezier(x+curl*.5f-1,-h,x+.68f*r+curl,-h*.74f,x+r*.9f,-h*.31f,x+r,1);
                        g.FillPath(flame,path);
                    }
                }
            }
            if(heat>.49){
                for(int i=0;i<(int)(11*heat);i++){
                    double a=(seconds*(.7+(i%3)*.2)+i*.727)%1;
                    float x=(float)(width*((.18+i*.38197)%1)+Math.Sin(t+i*3.1)*a*3);
                    using(var spark=new SolidBrush(Color.FromArgb((int)(255*heat*Math.Sin(a*Math.PI)),light)))
                        g.FillEllipse(spark,x-.75f,-5.35f-(float)a*18,1.5f,2.7f);
                }
            }
            g.FillRectangle(bar,0,0,width,2);
            using(var b=new SolidBrush(Color.FromArgb((int)(255*heat),light)))g.FillRectangle(b,0,0,width,1.25f);
        }
    }
}
