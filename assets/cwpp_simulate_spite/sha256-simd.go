package main

import (
    "crypto/sha256"
    "flag"
    "fmt"
    "github.com/minio/sha256-simd"
    "io/ioutil"
    "log"
    "os"
    "path/filepath"
    "time"
)

func main() {
    // 使用 flag 包解析命令行参数，接收目录路径
    dir := flag.String("dir", "", "The directory to hash")
    flag.Parse()

    // 检查目录路径是否为空
    if *dir == "" {
        log.Fatal("Please specify a directory using the -dir flag.")
    }

    // 记录开始时间
    start := time.Now()

    // 遍历目录并计算每个文件的哈希值
    err := filepath.Walk(*dir, func(path string, info os.FileInfo, err error) error {
        if err != nil {
            return err
        }

        // 只处理文件
        if !info.IsDir() {
            hash, err := calculateFileHash(path)
            if err != nil {
                log.Printf("Error calculating hash for file %s: %v\n", path, err)
                return err
            }
            fmt.Printf("File: %s, SHA256 Hash: %x\n", path, hash)
        }
        return nil
    })

    if err != nil {
        log.Fatalf("Error walking the directory: %v\n", err)
    }

    // 计算并输出总耗时
    duration := time.Since(start)
    fmt.Printf("Total time taken: %v\n", duration)
}

// 计算单个文件的 SHA256 哈希值
func calculateFileHash(path string) ([]byte, error) {
    // 读取文件内容
    fileData, err := ioutil.ReadFile(path)
    if err != nil {
        return nil, err
    }

    // 使用 AVX512 优化的 SHA256 计算哈希
    server := sha256simd.NewAvx512Server()
    h := sha256simd.NewAvx512(server)
    h.Write(fileData)
    return h.Sum(nil), nil
}

