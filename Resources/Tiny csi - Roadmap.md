---
domain: kubernetes
tags: [storage, devops, golang, containerization, networking]
date: 2026-12-20
para: Resources
project: null
---
> [!abstract] Goal
> Write a minimal CSI driver, backed by **loop devices**, to learn Linux storage internals (block devices, filesystems, mounts, mount namespaces) and how Kubernetes builds a pod's storage.
> Each volume is a sparse `.img` file on the node, turned into a block device with `losetup`, formatted with ext4 and mounted into the pod.
> Pairs with [[tiny-cni]]: "I built the network and storage plugins a node uses to set up a pod."

## Mental model

```
PVC ──► external-provisioner ──► CreateVolume      (sparse .img file)
                                      │
pod scheduled on node ──► kubelet ──► NodeStageVolume   (losetup + mkfs + mount → globalmount)
                                      │
                                      ▼
                                 NodePublishVolume (bind mount → /var/lib/kubelet/pods/<uid>/volumes/...)
                                      │
                                      ▼
                    containerd/runc bind-mounts it into the container's mount namespace
```

Teardown runs in reverse: `NodeUnpublish` → `NodeUnstage` → `DeleteVolume`.

______________________________________________________________________

## Milestone 1: By hand, no Go (2-4h)

> [!tip] Why
> Same approach as tiny-cni: run every operation by hand first, so the Go code only automates things you already understand. Most of the hard debugging later (propagation, busy mounts) is easier once you've seen it manually.

- [ ] Create a sparse file: `fallocate -l 1G vol.img`, then compare `ls -lh` and `du -h` (apparent size vs blocks actually allocated)
- [ ] Attach it: `losetup --find --show vol.img` → `/dev/loopN`; check with `lsblk` and `losetup -a`
- [ ] Check for a filesystem: `blkid /dev/loopN` (empty before mkfs, so idempotency means "format only if empty")
- [ ] `mkfs.ext4 /dev/loopN`, then run `blkid` again
- [ ] Mount to a "staging" dir, then `mount --bind` it to two "target" dirs (two pods sharing one staged volume)
- [ ] Read-only bind: `mount -o remount,bind,ro <target>`
- [ ] Inspect: `findmnt`, `cat /proc/self/mountinfo` (look at the `shared:N` / `master:N` fields)
- [ ] Mount propagation experiment: `unshare -m` with `--propagation private` vs `shared`, mount something inside, and check whether the host sees it
- [ ] Teardown: `umount` the targets, then staging, then `losetup -d`. Try it in the wrong order and read the `target is busy` error
- [ ] Bonus: `truncate -s 2G vol.img` → `losetup -c /dev/loopN` → `resize2fs /dev/loopN` (the device is resized first, then the filesystem)

**Done when:** you can explain each line of `findmnt` output for your staging and target mounts.

______________________________________________________________________

## Milestone 2: Identity + node services, static PVs (8-12h)

- [ ] Go module setup: gRPC server on a Unix socket (`/csi/csi.sock`)
- [ ] **Identity service:** `GetPluginInfo`, `GetPluginCapabilities`, `Probe`
- [ ] **Node service:**
  - [ ] `NodeGetInfo` (node ID, plus topology segment, see M3)
  - [ ] `NodeGetCapabilities` → advertise `STAGE_UNSTAGE_VOLUME`
  - [ ] `NodeStageVolume`: losetup → blkid → mkfs if empty → mount at `staging_target_path`
  - [ ] `NodePublishVolume`: bind mount staging → `target_path`, honour `readonly`
  - [ ] `NodeUnpublishVolume` / `NodeUnstageVolume`: umount + `losetup -d`
  - [ ] **Idempotency** on every call: already mounted? already attached to a loop device? Then return success
- [ ] Deployment: DaemonSet with
  - [ ] your driver container (privileged, `/dev` mounted from the host)
  - [ ] `node-driver-registrar` sidecar
  - [ ] `/var/lib/kubelet` hostPath with **`mountPropagation: Bidirectional`**
  - [ ] `CSIDriver` object
  - [ ] Copy manifests from `csi-driver-host-path` instead of writing them from scratch
- [ ] Test with a hand-made PV (`csi.volumeHandle` pointing at a pre-created `.img`) + PVC + pod
- [ ] Run **`csi-sanity`** against the socket

> [!warning] Expected pain point
> If propagation is wrong, every call reports success but the pod sees an empty dir. Debug with `findmnt` on the host and `cat /proc/<pid>/mountinfo` for the container's PID.

**Done when:** a pod writes a file, gets deleted and recreated, and the file is still there. `csi-sanity` node tests pass.

______________________________________________________________________

## Milestone 3: Controller service, dynamic provisioning, topology (6-10h)

- [ ] **Controller service:**
  - [ ] `ControllerGetCapabilities` → `CREATE_DELETE_VOLUME` (**not** `PUBLISH_UNPUBLISH_VOLUME`, see ADR-002)
  - [ ] `CreateVolume`: `fallocate` `<volume-id>.img`; respect `capacity_range`; idempotent on `name`
  - [ ] `DeleteVolume`: remove the file; idempotent if it's already gone
  - [ ] `ValidateVolumeCapabilities`: support `SINGLE_NODE_WRITER` only (ext4 can't be mounted on two nodes, see ADR-003)
- [ ] **Topology:**
  - [ ] Advertise `VOLUME_ACCESSIBILITY_CONSTRAINTS`
  - [ ] `NodeGetInfo` returns `accessible_topology: {tiny-csi/node: <nodename>}`
  - [ ] `CreateVolume` returns `accessible_topology` → kubelet/scheduler pins pods to that node
  - [ ] StorageClass with `volumeBindingMode: WaitForFirstConsumer`
- [ ] Run `external-provisioner` as a sidecar in the DaemonSet with **`--node-deployment=true`** (each node provisions its own volumes)
- [ ] RBAC for the provisioner
- [ ] Observe the PV controller binding: `kubectl get pvc -w`, then check the PV's `nodeAffinity`

**Done when:** a StorageClass + PVC + pod works end to end without any hand-made PV, and all `csi-sanity` tests pass.

______________________________________________________________________

## Milestone 4: Homelab + article (6-10h)

- [ ] Deploy via GitOps on the homelab
- [ ] `NodeGetVolumeStats` using `statfs()` → check that `kubelet_volume_stats_*` metrics show up in Grafana
- [ ] Capture real output for the article:
  - [ ] `crictl inspect <ctr>` → `mounts` section of the OCI spec
  - [ ] `findmnt` showing `globalmount` and the per-pod `mount` paths
  - [ ] `/proc/<pid>/mountinfo` from the container
  - [ ] `losetup -a` + `lsblk`
- [ ] Write the article: **"From PVC to a file in your container"** (see outline below)

______________________________________________________________________

## Stretch goals

- [ ] **Volume expansion** (+4-6h): `ControllerExpandVolume` (truncate the file) + `NodeExpandVolume` (`losetup -c` + `resize2fs`), with `allowVolumeExpansion: true`
- [ ] **Raw block mode** (+3-5h): `volumeMode: Block`, where you bind-mount the device node `/dev/loopN` to a file at `target_path` instead of a filesystem
- [ ] **Read-only many** on one node: several pods with `readOnly: true`
- [ ] **Snapshots**: `cp --sparse=always` of the `.img` + external-snapshotter (lower priority)
- [ ] Prometheus metrics from the driver itself, like tiny-agent (ops counters, loop devices in use)

______________________________________________________________________

## ADR candidates

- [ ] **ADR-001:** Loop devices over plain directories (hostPath-style), because they give a real block device, mkfs and a two-phase mount
- [ ] **ADR-002:** No `ControllerPublish`/attach step. Explain what attach is for (cloud API: connect the disk to the VM) and why a node-local file doesn't need it
- [ ] **ADR-003:** RWO only. Two kernels mounting the same ext4 corrupt it, and that's what ReadWriteMany drivers (NFS, CephFS) solve
- [ ] **ADR-004:** Where `.img` files live (`/var/lib/tiny-csi`) and what happens on node loss (data is gone, which is accepted for this project)
- [ ] (maybe) Raw `mount` syscalls vs `k8s.io/mount-utils`

______________________________________________________________________

## Article outline: "From PVC to a file in your container"

1. Hook: a volume isn't a filesystem *inside* the container, it's a bind mount of a host directory into the container's mount namespace
1. Control plane: PVC → provisioner → PV → binding → `WaitForFirstConsumer`
1. Node: kubelet volume manager (desired vs actual state reconcile loop)
1. Stage vs publish, and why there are two steps (format/mount once per node, bind mount per pod)
1. Mount propagation: why the driver needs `Bidirectional`
1. Proof section: real `findmnt` / `mountinfo` / `crictl inspect` output, tracing the chain the way the ClusterIP article traced KUBE-SVC → KUBE-SEP
1. Failure modes: Multi-Attach, stuck unmounts, `fsGroup` recursive chown

______________________________________________________________________

## Resources

### Spec & Kubernetes CSI

- [ ] CSI spec (`spec.md`): https://github.com/container-storage-interface/spec/blob/master/spec.md. Read the RPC lifecycle diagrams and the idempotency rules first
- [ ] Kubernetes CSI developer docs: https://kubernetes-csi.github.io/docs/ (Developing a CSI Driver, Deploying, Sidecar Containers, Topology)
- [ ] Kubernetes storage concepts: https://kubernetes.io/docs/concepts/storage/ (Volumes, Persistent Volumes, Storage Classes)
- [ ] Arslan Fatih, *How to write a Container Storage Interface (CSI) plugin*: https://arslan.io/2018/06/21/how-to-write-a-container-storage-interface-csi-plugin/ (a bit dated, but the clearest walkthrough)

### Reference code

- [ ] `csi-driver-host-path`: https://github.com/kubernetes-csi/csi-driver-host-path. The reference implementation; copy the deploy manifests from here
- [ ] `csi-test` / `csi-sanity`: https://github.com/kubernetes-csi/csi-test
- [ ] `external-provisioner` README (the `--node-deployment` section): https://github.com/kubernetes-csi/external-provisioner
- [ ] `node-driver-registrar`: https://github.com/kubernetes-csi/node-driver-registrar
- [ ] TopoLVM: https://github.com/topolvm/topolvm. A real node-local driver with topology (LVM-backed), to see how the "grown-up" version looks
- [ ] `k8s.io/mount-utils`: https://pkg.go.dev/k8s.io/mount-utils
- [ ] Kubernetes source, kubelet side: `pkg/volume/csi/` (`csi_attacher.go` = stage, `csi_mounter.go` = publish), `pkg/kubelet/volumemanager/`

### Linux storage & mounts

- [ ] man pages: `losetup(8)`, `mount(8)`, `mount(2)`, `umount(2)`, `fallocate(1)`, `blkid(8)`, `mkfs.ext4(8)`, `resize2fs(8)`, `statfs(2)`
- [ ] `mount_namespaces(7)`: the reference for shared subtrees and propagation types
- [ ] LWN, Michael Kerrisk, *Mount namespaces and shared subtrees* (2016) + *Mount namespaces, mount propagation, and unbindable mounts*: search "LWN mount namespaces shared subtrees"
- [ ] Kernel docs: `Documentation/filesystems/sharedsubtree.rst`

### Side reading (article material)

- [ ] Kubernetes blog, *Fixing the Subpath Volume Vulnerability in Kubernetes* (2018, CVE-2017-1002101): the `openat` + `/proc/self/fd` fix
- [ ] `pkg/volume/util/atomic_writer.go`: the ConfigMap/Secret `..data` symlink swap

______________________________________________________________________

## Debug toolbox

```bash
findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS,PROPAGATION
cat /proc/<pid>/mountinfo          # container view; check the shared:/master: fields
crictl inspect <ctr> | jq '.info.runtimeSpec.mounts'
losetup -a; lsblk
kubectl get volumeattachments      # should stay empty for tiny-csi (no attach step)
kubectl get csidriver,csinode -o yaml
journalctl -u kubelet | grep -i csi
```

## Links

- [[kubernetes-persistent-volumes-pvc-storageclass]]
- [[Hairpin bug - self-directed ClusterIP traffic is dropped]]
- [[Roadmap]]
- [[kubernetes-volumes-emptydir-sidecar]]
