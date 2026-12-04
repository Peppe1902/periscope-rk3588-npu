// Adattato da google/syzkaller/tools/syz-parse/syz-parse.go (API mgrconfig corrente)
package main

import (
	"bytes"
	"fmt"
	"io/ioutil"
	"os"

	"github.com/google/syzkaller/pkg/mgrconfig"
	"github.com/google/syzkaller/pkg/report"
	"github.com/google/syzkaller/sys/targets"
)

func main() {
	if len(os.Args) < 2 {
		usage()
		return
	}
	file := os.Args[1]
	kernelSrc := ""
	if len(os.Args) > 2 {
		kernelSrc = os.Args[2]
	}
	parseReport(file, kernelSrc)
}

func usage() {
	fmt.Fprintf(os.Stderr, "usage:\n")
	fmt.Fprintf(os.Stderr, "  syz-parse <CRASH.log> [<kernel src>]\n")
	os.Exit(1)
}

func parseReport(file, kernelSrc string) {
	log, err := ioutil.ReadFile(file)
	if err != nil {
		fmt.Printf("Error: %v\n", err)
		return
	}

	cfg := &mgrconfig.Config{
		Derived: mgrconfig.Derived{
			TargetOS:   "linux",
			TargetArch: "arm64",
			SysTarget:  targets.Get("linux", "arm64"),
		},
		KernelSrc: kernelSrc,
	}
	reporter, err := report.NewReporter(cfg)
	if err != nil {
		fmt.Printf("Error: %v\n", err)
		return
	}

	log = bytes.Replace(log, []byte("QDF BUG in"), []byte("BUG: QDF"), -1)
	log = bytes.Replace(log, []byte("DEBUG"), []byte("debug"), -1)
	log = bytes.Replace(log, []byte("WARNING"), []byte("warning"), -1)

	rep := reporter.Parse(log)
	if rep == nil {
		fmt.Printf("Couldn't find any reports\n")
		return
	}
	fmt.Printf("=======\n")
	fmt.Printf("Title: %v\n", rep.Title)
	fmt.Printf("Corrupted: %v\n", rep.Corrupted)
	fmt.Printf("Report:\n")
	fmt.Printf("%s\n", string(log[rep.StartPos:rep.EndPos]))
}
