package main

import (
	"fmt"
	"go.etcd.io/bbolt"
)

func main() {
	db, err := bbolt.Open("/var/lib/containerd/io.containerd.metadata.v1.bolt/meta.db", 0600, nil)
	if err != nil {
		panic(err)
	}
	defer db.Close()

	err = db.View(func(tx *bbolt.Tx) error {
		bucket := tx.Bucket([]byte("images"))
		if bucket != nil {
			fmt.Println("Images:")
			bucket.ForEach(func(k, v []byte) error {
				fmt.Printf("Key=%s, Value=%s\n", k, v)
				return nil
			})
		}
		return nil
	})
	if err != nil {
		panic(err)
	}
}

