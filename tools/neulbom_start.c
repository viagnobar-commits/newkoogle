// Windows x64 console launcher for the source distribution.
typedef unsigned short W;
typedef unsigned int D;
typedef void *H;
extern D GetModuleFileNameW(H,W*,D);
extern int SetCurrentDirectoryW(W*);
extern D GetSystemDirectoryW(W*,D);
extern int CreateProcessW(W*,W*,H,H,int,D,H,W*,void*,void*);
extern D WaitForSingleObject(H,D);
extern int GetExitCodeProcess(H,D*);
extern void ExitProcess(D);
static W path[32768], systemdir[32768];
static W cmd[] = L"cmd.exe /d /c NK_START.cmd";
static W suffix[]=L"\\cmd.exe";
static struct { D cb; unsigned char other[100]; } start = {104};
static struct { H process, thread; D pid,tid; } proc;
void entry(void) {
 D i=GetModuleFileNameW(0,path,32768),code=1;
 if (!i || i>=32768) ExitProcess(1);
 while(i && path[i-1]!=92) --i;
 path[i]=0;
 if(!i || !SetCurrentDirectoryW(path)) ExitProcess(2);
 i=GetSystemDirectoryW(systemdir,32768);
 if(!i || i>32750) ExitProcess(3);
 for(D j=0;j<9;++j)systemdir[i+j]=suffix[j];
 if(!CreateProcessW(systemdir,cmd,0,0,1,0,0,path,&start,&proc)) ExitProcess(4);
 WaitForSingleObject(proc.process,0xffffffff);
 GetExitCodeProcess(proc.process,&code);
 ExitProcess(code);
}
