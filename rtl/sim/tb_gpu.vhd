-- GPU contre le simulateur Python : compare l'image a la sortie VGA, pixel par pixel, cale sur les synchros (donnees : rtl/sim/gen_gpu.py).
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use std.textio.all; use std.env.all;
entity tb_gpu is end entity;
architecture sim of tb_gpu is
  signal clk, cls, v, rdy, idle, hs, vs : std_logic := '0'; signal cmd : std_logic_vector(23 downto 0) := (others => '0'); signal r, g, b : std_logic_vector(3 downto 0);
begin
  clk <= not clk after 5 ns;
  dut : entity work.gpu port map (clk => clk, cls => cls, v => v, cmd => cmd, rdy => rdy, idle => idle, r => r, g => g, b => b, hs => hs, vs => vs);
  process
    file f : text open read_mode is "gpu.txt"; variable ln : line; variable n, x, err, img, tot : integer := 0; type im_t is array (0 to 239) of string(1 to 320); variable im : im_t; variable c : integer; variable t0 : time;
  begin
    wait for 100 ns;
    loop
      readline(f, ln); read(ln, n); exit when n = 0; img := img + 1;
      for j in 1 to n loop
        readline(f, ln); read(ln, x); cls <= '0'; if x = 8 then cls <= '1'; end if; cmd(23 downto 20) <= std_logic_vector(to_unsigned(x, 4));
        for k in 4 downto 0 loop read(ln, x); cmd(4 * k + 3 downto 4 * k) <= std_logic_vector(to_unsigned(x, 4)); end loop;
        v <= '1'; loop wait until rising_edge(clk); exit when rdy = '1'; end loop; v <= '0';
      end loop;
      for y in 0 to 239 loop readline(f, ln); read(ln, im(y)); end loop;
      wait until rising_edge(clk); wait until rising_edge(clk); if idle = '0' then wait until idle = '1'; end if;
      wait until falling_edge(vs); t0 := now; wait until rising_edge(vs); assert now - t0 = 64 us report "largeur vs" severity failure;
      wait until rising_edge(hs); wait until rising_edge(hs);       -- vs finit a la ligne 492 ; reste 33 lignes
      err := 0;
      wait for 31 * 32 us;                                          -- fin de synchro de la ligne 524
      for y in 0 to 479 loop
        if y > 0 then wait until rising_edge(hs); end if; wait for 48 * 40 ns + 20 ns;
        for px in 0 to 639 loop
          c := 4 * to_integer(unsigned(r(3 downto 3))) + 2 * to_integer(unsigned(g(0 downto 0))) + to_integer(unsigned(b(1 downto 1)));
          if c /= character'pos(im(y / 2)(px / 2 + 1)) - 48 then err := err + 1; if err < 4 then report "image " & integer'image(img) & " x " & integer'image(px) & " y " & integer'image(y) & " : " & integer'image(c) & "/" & im(y / 2)(px / 2 + 1); end if; end if;
          wait for 40 ns;
        end loop;
      end loop;
      tot := tot + err; report "image " & integer'image(img) & " : " & integer'image(err) & " ecarts"; assert err = 0 report "ecarts" severity failure;
    end loop;
    report "gpu OK : " & integer'image(img) & " images"; stop;
  end process;
end architecture;
