-- Terminal serie + tokenizer materiel (meme algorithme que karl/tok.c : plus long morceau d'abord).
-- Ligne tapee -> <end> <user> morceaux... <karl> ; tokens generes -> texte. Les tokens speciaux ne sont pas affiches.
-- Le contexte est garde d'une demande a l'autre ; une ligne vide l'efface.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity terminal is
  port (clk : in std_logic;
        voc_we : in std_logic; voc_d : in std_logic_vector(7 downto 0);           -- 512 x (longueur, 8 caracteres), dans l'ordre
        rx : in std_logic_vector(7 downto 0); rx_v : in std_logic;
        tx : out std_logic_vector(7 downto 0); tx_v : out std_logic; tx_ready : in std_logic;
        p_tok : out unsigned(8 downto 0); p_valid, p_clear, p_last : out std_logic; p_ready : in std_logic;
        g_tok : in unsigned(8 downto 0); g_valid, g_done : in std_logic; abort, active : out std_logic);
end entity;
architecture rtl of terminal is
  type st_t is (T_BANNER, T_EDIT, T_HEAD, T_WAITP, T_LOAD, T_SCAN, T_EMIT, T_TAIL, T_GEN, T_PRINT0, T_PRINT1, T_PRINT);
  signal st, nxt : st_t := T_BANNER;
  signal bwe, bv0 : std_logic := '0'; signal bwa, bra : unsigned(7 downto 0) := (others => '0'); signal bwd : std_logic_vector(7 downto 0) := (others => '0');   -- ligne tapee, en memoire
  signal len, i : unsigned(8 downto 0) := (others => '0'); signal lastc : std_logic_vector(7 downto 0) := x"20";
  signal bq : std_logic_vector(7 downto 0); signal bq_v : std_logic := '0';
  signal win, piece : std_logic_vector(63 downto 0) := (others => '0');
  signal k : unsigned(9 downto 0) := (others => '0');
  -- vocabulaire
  signal vsh, vw, vq : std_logic_vector(71 downto 0) := (others => '0'); signal vb : natural range 0 to 8 := 0; signal va, vwa, ra : unsigned(8 downto 0) := (others => '0'); signal vwe : std_logic := '0';
  signal s1_v, s2_v, s3_v, hit : std_logic := '0'; signal s1_i, s2_i, s3_i, best : unsigned(8 downto 0) := (others => '0'); signal s3_l, blen : unsigned(3 downto 0) := (others => '0'); signal eq : std_logic_vector(7 downto 0) := (others => '0');
  signal plen : unsigned(3 downto 0) := (others => '0'); signal fin : std_logic := '0'; signal forget : std_logic := '1';
  -- file d'emission
  type fifo_t is array (0 to 63) of std_logic_vector(7 downto 0); signal f : fifo_t := (others => (others => '0')); signal fw, fr : unsigned(5 downto 0) := (others => '0'); signal tv, pw : std_logic := '0'; signal pd : std_logic_vector(7 downto 0) := (others => '0');   -- un seul port d'ecriture, en registre
  constant BANNER : string := CR & LF & "Karl" & CR & LF & "> ";
  signal bi : natural range 1 to BANNER'length + 1 := 1;
begin
  u_v : entity work.ram_sdp generic map (AW => 9, DW => 72) port map (clk, vwe, vwa, vw, ra, vq);
  u_b : entity work.ram_sdp generic map (AW => 8, DW => 8) port map (clk, bwe, bwa, bwd, bra, bq);
  tx <= f(to_integer(fr)); tx_v <= tv;
  hit <= '1' when eq = x"FF" else '0';
  process (clk)
    variable w : unsigned(5 downto 0); variable l : unsigned(3 downto 0);
    procedure put(c : std_logic_vector(7 downto 0)) is begin pw <= '1'; pd <= c; end procedure;
  begin if rising_edge(clk) then
    vwe <= '0'; abort <= '0'; bwe <= '0'; pw <= '0'; if pw = '1' then f(to_integer(fw)) <= pd; fw <= fw + 1; end if;
    active <= '1'; if st = T_EDIT and fw = fr and tv = '0' and pw = '0' then active <= '0'; end if;
    if voc_we = '1' then
      vsh <= voc_d & vsh(71 downto 8);
      if vb = 8 then vb <= 0; vwe <= '1'; vw <= voc_d & vsh(71 downto 8); vwa <= va; va <= va + 1; else vb <= vb + 1; end if;
    end if;
    tv <= '0'; if fw /= fr and tx_ready = '1' and tv = '0' then tv <= '1'; end if;
    if tv = '1' then fr <= fr + 1; end if;

    case st is
      when T_BANNER => if bi <= BANNER'length then put(std_logic_vector(to_unsigned(character'pos(BANNER(bi)), 8))); bi <= bi + 1; else st <= T_EDIT; len <= (others => '0'); lastc <= x"20"; end if;
      when T_EDIT =>
        bra <= len(7 downto 0) - 1; lastc <= bq; if len = 0 then lastc <= x"20"; end if;      -- dernier caractere, aussi apres un retour arriere
        if rx_v = '1' then
          if rx = x"0D" or rx = x"0A" then
            if len /= 0 then
              if lastc = x"20" then len <= len - 1; end if;                        -- espace final
              put(x"0A"); st <= T_HEAD; k <= (others => '0');
            else forget <= '1'; st <= T_BANNER; bi <= BANNER'length - 3; end if;    -- ligne vide : nouvelle invite, contexte oublie
          elsif rx = x"08" or rx = x"7F" then
            if len /= 0 then len <= len - 1; put(x"08"); k <= to_unsigned(1, 10); st <= T_PRINT; nxt <= T_EDIT; plen <= x"2"; piece(15 downto 0) <= x"0820"; fin <= '0'; end if;
          elsif unsigned(rx) >= 32 and unsigned(rx) < 127 and len /= 255 and not (rx = x"20" and lastc = x"20") then
            bwe <= '1'; bwa <= len(7 downto 0); bwd <= rx; len <= len + 1; lastc <= rx; put(rx);
          end if;
        end if;
      when T_HEAD =>                                                              -- <end> puis <user>
        put(x"0D"); p_tok <= (others => '0'); p_clear <= forget; forget <= '0'; p_last <= '0'; p_valid <= '1'; st <= T_WAITP; nxt <= T_HEAD;
        if k = 1 then p_tok <= to_unsigned(1, 9); p_clear <= '0'; nxt <= T_LOAD; i <= (others => '0'); end if;
        k <= k + 1;
      when T_WAITP => if p_ready = '1' then p_valid <= '0'; st <= nxt; if nxt /= T_HEAD then k <= (others => '0'); end if; end if;
      when T_LOAD =>                                                              -- fenetre de 8 caracteres
        bra <= resize(i + k(3 downto 0), 8); bv0 <= '0'; if i + k(3 downto 0) < len then bv0 <= '1'; end if; bq_v <= bv0;
        if k > 1 then if bq_v = '1' then win <= bq & win(63 downto 8); else win <= x"00" & win(63 downto 8); end if; end if;
        k <= k + 1; if k = 9 then k <= (others => '0'); st <= T_SCAN; blen <= (others => '0'); end if;
      when T_SCAN => k <= k + 1; if k = 520 then st <= T_EMIT; end if;
      when T_EMIT =>
        k <= (others => '0');
        if blen = 0 then i <= i + 1; st <= T_LOAD; nxt <= T_LOAD; if i + 1 >= len then st <= T_TAIL; end if;
        else p_tok <= best; p_clear <= '0'; p_last <= '0'; p_valid <= '1'; i <= i + blen; st <= T_WAITP; nxt <= T_LOAD; if i + blen >= len then nxt <= T_TAIL; end if; end if;
      when T_TAIL => p_tok <= to_unsigned(2, 9); p_clear <= '0'; p_last <= '1'; p_valid <= '1'; st <= T_WAITP; nxt <= T_GEN;
      when T_GEN =>
        if rx_v = '1' and rx = x"03" then abort <= '1'; end if;
        if g_valid = '1' then fin <= g_done; st <= T_PRINT0; end if;
      when T_PRINT0 => st <= T_PRINT1;                                            -- lecture synchrone du morceau
      when T_PRINT1 => plen <= unsigned(vq(3 downto 0)); piece <= vq(71 downto 8); k <= (others => '0'); st <= T_PRINT; nxt <= T_GEN;
      when T_PRINT =>
        if plen = 0 then st <= nxt; if fin = '1' then fin <= '0'; st <= T_BANNER; bi <= BANNER'length - 3; len <= (others => '0'); lastc <= x"20"; end if;
        elsif piece(7 downto 0) = x"0A" and k = 0 then put(x"0D"); k <= to_unsigned(1, 10);
        else put(piece(7 downto 0)); piece <= x"00" & piece(63 downto 8); plen <= plen - 1; end if;
    end case;

    ---------------------------------------------------------------- comparaison : une entree par cycle
    ra <= k(8 downto 0); if st = T_GEN then ra <= g_tok; end if;
    s1_v <= '0'; if st = T_SCAN and k < 512 then s1_v <= '1'; end if; s1_i <= k(8 downto 0);
    s2_v <= s1_v; s2_i <= s1_i; s3_v <= s2_v; s3_i <= s2_i; l := unsigned(vq(3 downto 0)); s3_l <= l;
    for j in 0 to 7 loop
      eq(j) <= '0'; if vq(8*j+15 downto 8*j+8) = win(8*j+7 downto 8*j) or j >= l then eq(j) <= '1'; end if;
    end loop;
    if s3_v = '1' and hit = '1' and s3_l > blen then blen <= s3_l; best <= s3_i; end if;
  end if; end process;
end architecture;
