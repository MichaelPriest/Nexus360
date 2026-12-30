/* Read-only address mapping observation, foreground XEX only. */
#include <xsdk/kernel.h>
#include <stdio.h>
#include <stdint.h>
#include "address_probe.h"

static char report[2048];
static unsigned used;
static int failed;
static void append_line(uint32_t addr, int mapped) {
    if (failed) return;
    const int n=snprintf(report+used,sizeof(report)-used,
                         "NEXUS_MAP_PAGE %08X %u\n",(unsigned)addr,(unsigned)mapped);
    if(n<0 || (unsigned)n>=sizeof(report)-used){ failed=1; return; }
    used+=(unsigned)n;
}
static int query(uint32_t address) {
    /* No load, dereference, write, allocation or permission changes at this VA. */
    return MmIsAddressValid((const void *)(uintptr_t)address)!=0;
}
static int save_report(void) {
    /* Fail if the report exists. Never overwrite or fall back to other volumes. */
    static const char filename[]="game:\\NexusMapProbe-report.txt";
    const ANSI_STRING name={.length=sizeof(filename)-1,
        .maximum_length=sizeof(filename),.pointer=filename};
    const OBJECT_ATTRIBUTES attrs={.root_directory=OB_DOS_DEVICES,.name=&name};
    IO_STATUS_BLOCK io={0};
    HANDLE file;
    NTSTATUS status=NtCreateFile(&file,GENERIC_WRITE|SYNCHRONIZE,&attrs,&io,NULL,
        FILE_ATTRIBUTE_NORMAL,0,FILE_CREATE,FILE_SYNCHRONOUS_IO_NONALERT|FILE_NON_DIRECTORY_FILE);
    if(status!=0) return 0;
    status=NtWriteFile(file,0,NULL,NULL,&io,report,used,NULL);
    const int complete=status==0 && io.status==0 && io.information==used;
    int flushed=0;
    if(complete)flushed=NtFlushBuffersFile(file,&io)==0;
    const NTSTATUS closed=NtClose(file);
    return complete&&flushed&&closed==0;
}
int main(void) {
    const XBOX_KRNL_VERSION *kv=XboxKrnlVersion;
    if(!kv || kv->major!=2 || kv->minor!=0 || kv->build!=17559 || kv->qfe!=0){
        DbgPrint("NexusMapProbe: unsupported kernel; no page query\n");
        return 2;
    }
    const int header=snprintf(report,sizeof(report),
        "NEXUS_MAP_PROBE_V1 kernel=2.0.17559.0 base=91440000 pages=32\n");
    if(header<0 || (unsigned)header>=sizeof(report))return 3;
    used=(unsigned)header;
    const unsigned mapped=nexus_map_probe(query,append_line);
    if(failed)return 3;
    const int tail=snprintf(report+used,sizeof(report)-used,"NEXUS_MAP_END mapped=%u\n",mapped);
    if(tail<0 || (unsigned)tail>=sizeof(report)-used)return 3;
    used+=(unsigned)tail;
    if(!save_report()){DbgPrint("NexusMapProbe: report not saved or already exists\n");return 4;}
    /* Indicates an observation, never permission to load. */
    return mapped?1:0;
}
